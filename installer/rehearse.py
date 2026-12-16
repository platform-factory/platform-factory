"""Verify private source comparisons in a new disposable kind cluster. No sync."""

import argparse
import contextlib
import datetime
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from installer import config, github, planning, release
from installer.release import Problem, require

CHART_NAME = "argo-cd-10.2.2.tgz"
CHART_DIGEST = "4ee0aa7e01697f230c6e946fd5757f61503287db9af2d2d6bb975874ff6393b4"
ARGO_TAG = "v3.4.19"
REFS = {
    "quay.io/argoproj/argocd:" + ARGO_TAG: "5522c7d325415e8bcc55296d68aef9780da03679e019562ddfdf161ee2728d56",
    "ecr-public.aws.com/docker/library/redis:8.2.3-alpine": "08ad0b1d280850169a790dba1393ff7a90aef951fc19632cf4d3ce4f78e679ba",
}


def linux_platform(os_type, arch):
    known = {"aarch64": "arm64", "arm64": "arm64", "x86_64": "amd64", "amd64": "amd64"}
    require(
        os_type == "linux" and arch in known,
        "Use a local Linux ARM64 or AMD64 Docker engine.",
    )
    return "linux/" + known[arch]


def expected_image(ref, meta, platform):
    pinned = ref.rsplit(":", 1)[0] + "@sha256:" + REFS[ref]
    require(
        pinned in (meta.get("RepoDigests") or []),
        "Image digest differs from the pinned index.",
    )
    require(
        f"{meta.get('Os')}/{meta.get('Architecture')}" == platform,
        "Image platform differs from the engine.",
    )


def chart_path():
    explicit = os.environ.get("PF_ARGO_CHART")
    if explicit:
        return Path(explicit).expanduser().resolve()
    base = Path.home() / ("Library/Caches" if sys.platform == "darwin" else ".cache")
    cache = Path(
        os.environ.get(
            "HELM_REPOSITORY_CACHE",
            Path(os.environ.get("XDG_CACHE_HOME", base)) / "helm/repository",
        )
    )
    return (cache / CHART_NAME).resolve()


def chart_copy(path, tmp):
    require(
        path.is_file() and path.stat().st_size < 5 * 1024**2,
        "Set PF_ARGO_CHART to the pinned chart archive.",
    )
    data = path.read_bytes()
    require(
        hashlib.sha256(data).hexdigest() == CHART_DIGEST,
        "Argo CD chart digest mismatch.",
    )
    target = tmp / CHART_NAME
    target.write_bytes(data)
    return target


def inputs(path, target):
    cfg = config.load(path)
    pins = release.pins()
    require(
        target in ("development", "staging") and target in cfg["environments"],
        "Choose a selected development or staging environment.",
    )
    # Only import the pinned providers after checking every companion.
    info, files = planning.build(cfg, pins)
    apps = {
        "platform-management": files["management-root.json"],
        "platform-config": files[target + "-root.json"],
    }
    for repo, app in apps.items():
        spec = app["spec"]
        expected = f"https://github.com/{cfg['github']['owner']}/{repo}.git"
        require(
            app["kind"] == "Application"
            and app["metadata"]["namespace"] == "argocd"
            and spec["source"]["repoURL"] == expected
            and spec["source"]["targetRevision"] == pins[repo]
            and spec["source"]["path"]
            == ("apps" if repo == "platform-management" else "fleet/dev")
            and spec["destination"]
            == {"server": "https://kubernetes.default.svc", "namespace": "argocd"}
            and "operation" not in app
            and "automated" not in spec.get("syncPolicy", {})
            and "sources" not in spec
            and not app["metadata"].get("finalizers"),
            "Unexpected source, destination or sync policy.",
        )
    return (
        cfg["github"],
        apps,
        sorted(info["environments"][target]["domains"]),
        info["planSHA256"],
    )


def load_lab():
    location = release.ROOT / "edge-config/fleet/private"
    sys.path.insert(0, str(location))
    import kind_check

    require(
        Path(kind_check.__file__).resolve() == location / "kind_check.py",
        "Unexpected kind module.",
    )
    return kind_check


def install(lab, tmp, name, k, config, chart, helm):
    platform = linux_platform(
        lab.run("docker", "info", "--format", "{{.OSType}}"),
        lab.run("docker", "info", "--format", "{{.Architecture}}"),
    )
    for ref in REFS:
        meta = json.loads(
            lab.run("docker", "image", "inspect", "--format", "{{json .}}", ref)
        )
        expected_image(ref, meta, platform)
    node = name + "-control-plane"
    for ref in REFS:
        archive = tmp / "image.tar"
        lab.run(
            "docker", "image", "save", f"--platform={platform}", "-o", str(archive), ref
        )
        with archive.open("rb") as stream:
            subprocess.run(
                [
                    "docker",
                    "exec",
                    "-i",
                    node,
                    "ctr",
                    "-n",
                    "k8s.io",
                    "images",
                    "import",
                    f"--platform={platform}",
                    "-",
                ],
                stdin=stream,
                stdout=subprocess.DEVNULL,
                timeout=120,
                check=True,
            )
        archive.unlink()
        require(
            ref
            in lab.run(
                "docker", "exec", node, "ctr", "-n", "k8s.io", "images", "list", "-q"
            ).splitlines(),
            "Preload failed",
        )
    print(
        "Installing the checked Argo CD chart on loopback.", file=sys.stderr, flush=True
    )
    lab.run(
        helm,
        "install",
        "pilot",
        str(chart),
        "--kubeconfig",
        str(tmp / "cluster.conf"),
        "--kube-context",
        "kind-" + name,
        "-n",
        "argocd",
        "--create-namespace",
        "--set",
        "dex.enabled=false,notifications.enabled=false,applicationSet.replicas=0",
        "--set-string",
        r"configs.cm.admin\.enabled=false,global.image.tag=" + ARGO_TAG,
        "-f",
        "-",
        "--wait",
        "--timeout",
        "180s",
        data=json.dumps(config),
        timeout=210,
    )
    lab.run(*k, "-n", "argocd", "get", "appproject", "default")

    return platform


def current(lab, k, name):
    return json.loads(lab.run(*k, "get", "application", name, "-o", "json"))


def wait_compare(lab, k, app, denied, domains):
    name = app["metadata"]["name"]
    revision = app["spec"]["source"]["targetRevision"]
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        obj = current(lab, k, name)
        status = obj.get("status", {})
        require(
            "operation" not in obj and not status.get("operationState"),
            "Unexpected sync operation",
        )
        require(
            "automated" not in obj["spec"].get("syncPolicy", {}),
            "Automatic sync detected",
        )
        require(
            obj["spec"]["source"] == app["spec"]["source"]
            and "sources" not in obj["spec"]
            and obj["spec"]["destination"] == app["spec"]["destination"],
            "Wrong source",
        )
        conditions = status.get("conditions", [])
        errors = [c for c in conditions if c["type"].endswith("Error")]
        if denied and any(
            c["type"] == "ComparisonError"
            and any(
                s in c["message"].lower()
                for s in (
                    "authentication required",
                    "could not read username",
                    "repository not found",
                    "authentication failed",
                    "permission denied (publickey)",
                    "access denied",
                    "cannot prompt",
                    "terminal prompts disabled",
                )
            )
            for c in errors
        ):
            require(
                not status.get("resources"),
                "Anonymous source comparison unexpectedly succeeded",
            )
            return {"error": "ComparisonError", "read": "denied"}
        sync = status.get("sync", {})
        if (
            not denied
            and not errors
            and sync.get("revision") == revision
            and status.get("resources")
        ):
            rows = [(r["kind"], r["name"]) for r in status["resources"]]
            require(
                sync["status"] == "OutOfSync", "Expected a comparison without a sync"
            )
            if name == "workload-root":
                require(
                    sorted(n for t, n in rows if t == "Namespace") == domains,
                    "Missing team namespace",
                )
            else:
                require(
                    ("ConfigMap", "environment-plan") in rows, "Missing planner input"
                )
                require(
                    not any(t == "Job" for t, n in rows), "Unexpected installer job"
                )
            return {
                "read": "ok",
                "commit": revision,
                "objects": len(rows),
                "status": sync["status"],
                "namespaces": sorted(n for t, n in rows if t == "Namespace"),
            }
        time.sleep(2)
    raise Problem(
        "Controller comparison timed out. Inspect the expected private source and permissions."
    )


def copies(tmp, apps, github_settings, hosted):
    work = tmp / "web"
    work.mkdir(mode=0o700)
    access = ("GH_TOKEN", "GITHUB_TOKEN", "GH_CONFIG_DIR") if hosted else ()
    env = {
        key: os.environ[key] for key in ("PATH", "HOME", *access) if key in os.environ
    }
    env.update(
        GIT_TERMINAL_PROMPT="0",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GH_HOST="github.com",
        GH_PROMPT_DISABLED="1",
    )
    for repo, app in apps.items():
        target = work / (repo + ".git")
        src = app["spec"]["source"]
        pin = src["targetRevision"]
        require(
            repo in github.ROOTS and github.SHA.fullmatch(pin),
            "Unexpected root or revision.",
        )
        if hosted:
            require(
                src["repoURL"]
                == f"https://github.com/{github_settings['owner']}/{repo}.git",
                "Unexpected private repository URL.",
            )
            base = f"repos/{github_settings['owner']}/{repo}"
            github.expect_identity(github.gh(base), github_settings, repo)
            require(
                github.gh(base + "/commits/" + pin)["sha"] == pin,
                "Private revision unavailable.",
            )
            url = src["repoURL"]
        else:
            url = str(release.ROOT / repo)

        def git(*args, directory=target):
            return subprocess.check_output(
                [
                    "git",
                    "-c",
                    "core.hooksPath=/dev/null",
                    "-c",
                    "credential.helper=",
                    "-c",
                    "credential.https://github.com.helper=!gh auth git-credential",
                    "-c",
                    "http.followRedirects=false",
                    "-C",
                    directory,
                    *args,
                ],
                env=env,
                text=True,
                timeout=100,
                stderr=subprocess.DEVNULL,
            ).strip()

        git("init", "--bare", "--initial-branch=main", str(target), directory=tmp)
        git("fetch", "--no-tags", url, pin + ":refs/heads/main")
        require(
            git("rev-parse", "HEAD") == pin and not git("remote"),
            "Mirror pin or origin mismatch.",
        )
        git("config", "http.receivepack", "false")
        git("fsck", "--full", "--no-dangling")
    return work


def mirror_config():
    """Build authorization rules from the two fixed public repository names."""
    conf = """
server.modules = ( "mod_openssl", "mod_auth", "mod_authn_file", "mod_alias", "mod_setenv", "mod_cgi" )
server.document-root = "/var/www"
server.port = 8443
server.errorlog = "/dev/stderr"
ssl.engine = "enable"
ssl.pemfile = "/srv/server.crt"
ssl.privkey = "/run/mirror/server.key"
auth.backend = "htpasswd"
auth.backend.htpasswd.userfile = "/run/mirror/users"
alias.url = ( "/mirror" => "/usr/libexec/git-core/git-http-backend" )
$HTTP["url"] =~ "^/mirror" {
  cgi.assign = ( "" => "" )
  setenv.set-environment = ( "GIT_PROJECT_ROOT" => "/srv", "GIT_HTTP_EXPORT_ALL" => "1" )
}
"""
    for repo in github.ROOTS:
        conf += f"""
$HTTP["url"] =^ "/mirror/{repo}.git/" {{
  auth.require = ( "/" => ( "method" => "basic", "realm" => "adoption", "require" => "user={repo}" ) )
}}
"""
    return conf


def mirror_file(cid, name, payload):
    """Pipe sensitive files into the disposable server's private tmpfs."""
    require(name in ("users", "server.key"), "Unexpected mirror file.")
    subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            cid,
            "sh",
            "-c",
            f"umask 077 && cat > /run/mirror/{name}",
        ],
        input=payload,
        capture_output=True,
        check=True,
        timeout=20,
    )


def mirror_credentials(cid):
    passwords = {}
    records = []
    for repo in github.ROOTS:
        password = secrets.token_urlsafe(32)
        # OpenSSL generates a fresh salt for each SHA-512 crypt verifier.
        digest = subprocess.check_output(
            ["openssl", "passwd", "-6", "-stdin"],
            input=(password + "\n").encode("ascii"),
            stderr=subprocess.DEVNULL,
            timeout=10,
        ).strip()
        require(
            re.fullmatch(rb"\$6\$[./a-zA-Z0-9]{16}\$[./a-zA-Z0-9]{86}", digest),
            "Expected an OpenSSL SHA-512 crypt verifier.",
        )
        records.append(repo.encode("ascii") + b":" + digest + b"\n")
        passwords[repo] = password
    mirror_file(cid, "users", b"".join(records))
    return passwords


@contextlib.contextmanager
def disposable_git(lab, work, name, apps):
    """Serve two read-only copies on an isolated Docker network with no published ports."""
    require(set(apps) == set(github.ROOTS), "Unexpected mirror repositories.")
    img = (
        "alpine@sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2"
    )
    server = name + "-git"
    cid = lab.run(
        "docker",
        "run",
        "--pull=missing",
        "-d",
        "--name",
        server,
        "--network",
        name,
        "--tmpfs",
        "/run/mirror:rw,noexec,nosuid,nodev,size=1m,mode=0700",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--entrypoint",
        "/bin/sleep",
        img,
        "420",
    )
    try:
        networks = json.loads(
            lab.run(
                "docker",
                "inspect",
                "--format",
                "{{json .NetworkSettings.Networks}}",
                cid,
            )
        )
        ip = networks[name]["IPAddress"]
        require(
            set(networks) == {name} and not lab.run("docker", "port", cid),
            "Exposed Git port",
        )
        lab.run(
            "docker",
            "exec",
            cid,
            "apk",
            "add",
            "--no-cache",
            "git=2.52.1-r0",
            "git-daemon=2.52.1-r0",
            "lighttpd=1.4.85-r0",
            "lighttpd-mod_auth=1.4.85-r0",
        )
        packages = lab.run("docker", "exec", cid, "apk", "info", "-v").splitlines()
        ssl = [p for p in packages if p.startswith("libssl3-")]
        require(len(ssl) == 1, "Cannot identify the local mirror TLS package.")
        tls_library = ssl[0]
        (work / "git.conf").write_text(mirror_config())
        passwords = mirror_credentials(cid)
        key = subprocess.check_output(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-subj",
                f"/CN={ip}",
                "-addext",
                f"subjectAltName=IP:{ip}",
                "-days",
                "1",
                "-keyout",
                "-",
                "-out",
                str(work / "server.crt"),
            ],
            stderr=subprocess.DEVNULL,
            timeout=20,
        )
        mirror_file(cid, "server.key", key)
        archive = work.parent / "mirrors.tar"
        lab.run("tar", "-C", str(work), "-cf", str(archive), ".")
        with archive.open("rb") as stream:
            subprocess.run(
                [
                    "docker",
                    "exec",
                    "-i",
                    cid,
                    "tar",
                    "-C",
                    "/srv",
                    "--no-same-owner",
                    "-xf",
                    "-",
                ],
                stdin=stream,
                check=True,
                timeout=30,
            )
        archive.unlink()
        lab.run("docker", "exec", cid, "lighttpd", "-tt", "-f", "/srv/git.conf")
        lab.run("docker", "exec", "-d", cid, "lighttpd", "-D", "-f", "/srv/git.conf")
        host = f"https://{ip}:8443/mirror"
        # Trust the disposable certificate only in the local controller.
        config = {
            "configs": {
                "tls": {"certificates": {ip: (work / "server.crt").read_text()}}
            }
        }
        yield host, passwords, config, tls_library
    finally:
        lab.run("docker", "rm", "-f", cid)


def compare_mirrors(lab, k, apps, report, host, passwords, domains):
    report["localHTTPS"] = {}
    for repo, app in apps.items():
        app["spec"]["source"]["repoURL"] = f"{host}/{repo}.git"
    for correct in (False, True):
        for repo, app in apps.items():
            user = repo if correct else next(other for other in apps if other != repo)
            secret = {
                "apiVersion": "v1",
                "kind": "Secret",
                "metadata": {
                    "name": repo,
                    "namespace": "argocd",
                    "labels": {"argocd.argoproj.io/secret-type": "repository"},
                },
                "stringData": {
                    "type": "git",
                    "url": app["spec"]["source"]["repoURL"],
                    "username": user,
                    "password": passwords[user],
                },
            }
            result = subprocess.run(
                [*k, "create", "-f", "-"],
                input=json.dumps(secret),
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            require(result.returncode == 0, "Unable to set local credential")
        time.sleep(2)
        for app in apps.values():
            lab.run(*k, "create", "-f", "-", data=json.dumps(app))
        for repo, app in apps.items():
            result = wait_compare(lab, k, app, not correct, domains)
            print(
                repo,
                "correct credential" if correct else "swapped credential",
                result["read"],
                file=sys.stderr,
                flush=True,
            )
            report["localHTTPS"].setdefault(repo, {})["own" if correct else "other"] = (
                result
            )
        for repo, app in apps.items():
            lab.run(
                *k,
                "delete",
                "application",
                app["metadata"]["name"],
                "--wait=true",
                "--timeout=30s",
            )
            lab.run(*k, "delete", "secret", repo, "--wait=true", "--timeout=30s")


def exercise(lab, k, apps, report, host, passwords, domains, hosted):
    a = [*k, "-n", "argocd"]
    if hosted:
        report["anonymousHTTPS"] = {}
        for app in apps.values():
            lab.run(*a, "create", "-f", "-", data=json.dumps(app))
        for repo, app in apps.items():
            report["anonymousHTTPS"][repo] = wait_compare(lab, a, app, True, domains)
            lab.run(
                *a,
                "delete",
                "application",
                app["metadata"]["name"],
                "--wait=true",
                "--timeout=30s",
            )
    compare_mirrors(lab, a, apps, report, host, passwords, domains)
    names = json.loads(lab.run(*k, "get", "namespaces", "-o", "json"))["items"]
    require(
        not set(
            domains + ["environments", "configconnector-operator-system"]
        ).intersection(row["metadata"]["name"] for row in names),
        "Unexpected namespace creation.",
    )


def rehearse(path, target, hosted):
    owner, apps, domains, digest = inputs(path, target)
    lab = load_lab()
    helm = shutil.which(os.environ.get("HELM", "helm"))
    require(helm, "Install Helm or set HELM.")
    report = {
        "scope": "Temporary local HTTPS mirrors on a disposable kind cluster. Comparison only. No sync.",
        "sources": "private GitHub reads by host"
        if hosted
        else "local pinned checkouts",
        "target": target,
        "planSHA256": digest,
        "chart": CHART_NAME,
        "chartSHA256": CHART_DIGEST,
        "images": REFS,
    }
    name = "pf-edge-" + secrets.token_hex(6)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        chart = chart_copy(chart_path(), tmp)
        work = copies(tmp, apps, owner, hosted)
        lab.isolate(tmp, name)
        with (
            contextlib.redirect_stdout(sys.stderr),
            lab.cluster(tmp, name) as k,
            disposable_git(lab, work, name, apps) as (
                host,
                passwords,
                settings,
                tls_library,
            ),
        ):
            report["mirrorTLS"] = tls_library
            report["platform"] = install(lab, tmp, name, k, settings, chart, helm)
            exercise(lab, k, apps, report, host, passwords, domains, hosted)
    report.update(
        clusterRemoved=True, observedUTC=datetime.datetime.now(datetime.UTC).isoformat()
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument(
        "--target", choices=("development", "staging"), default="development"
    )
    parser.add_argument(
        "--private-github",
        action="store_true",
        help="Use verified private GitHub copies for the local mirrors and test anonymous refusal.",
    )
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                rehearse(args.config, args.target, args.private_github), indent=2
            )
        )
    except Problem as error:
        print(str(error), file=sys.stderr)
        return 2
    except ModuleNotFoundError:
        print("Install installer/requirements.txt and PyJWT.", file=sys.stderr)
        return 2
    except Exception:  # noqa: BLE001 - do not echo private provider or controller responses
        print(
            "Rehearsal incomplete. Check repository visibility, pins and local tool prerequisites.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
