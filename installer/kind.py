"""Create one disposable kind cluster on the local Docker engine, isolated from host settings."""

import contextlib
import hashlib
import json
import os
import platform
import re
import subprocess
from pathlib import Path

import yaml

from .release import require

KIND_VERSION = "v0.33.0"
KIND = {
    "darwin-arm64": "0c8c7dbe5e23594a198b786c4bc13dacc101fa6196b0cb0b23a1ca44e61f4b4f",
    "darwin-amd64": "5a99f26f57246dc9319dd294803313197a0f34d33c525b3ea8b655db5916ece0",
    "linux-arm64": "20022bee6cfcd5086cb7234d218e3454e6090022f2a8f55d1fa7fcf42c3867a2",
    "linux-amd64": "aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d",
}
NODE = (
    "kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed"
)


def run(*cmd, data=None, timeout=180):
    return subprocess.run(
        cmd, input=data, text=True, check=True, stdout=subprocess.PIPE, timeout=timeout
    ).stdout.strip()


def isolate(tmp, name):
    # Resolve only the local socket, then discard all host config and credential settings.
    sock = os.environ.get("DOCKER_HOST") or run(
        "docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"
    )
    require(
        sock.startswith("unix:///") and Path(sock[7:]).is_socket(), "local Docker socket required"
    )
    path = os.environ["PATH"]
    os.environ.clear()
    os.environ.update(
        PATH=path,
        HOME=str(tmp),
        TMPDIR=str(tmp),
        DOCKER_HOST=sock,
        DOCKER_CONFIG=str(tmp / "docker"),
        KUBECONFIG=str(tmp / "cluster.conf"),
        KIND_EXPERIMENTAL_PROVIDER="docker",
        KIND_EXPERIMENTAL_DOCKER_NETWORK=name,
    )


def download_kind(tmp):
    arch = {"aarch64": "arm64", "x86_64": "amd64"}.get(platform.machine(), platform.machine())
    target = platform.system().lower() + "-" + arch
    require(target in KIND, "unsupported kind platform")
    path = tmp / "kind"
    run(
        "curl",
        "--disable",
        "-fsSL",
        "--max-time",
        "90",
        "-o",
        str(path),
        f"https://github.com/kubernetes-sigs/kind/releases/download/{KIND_VERSION}/kind-{target}",
    )
    require(hashlib.sha256(path.read_bytes()).hexdigest() == KIND[target], "kind checksum")
    path.chmod(0o700)
    return str(path)


def verify_target(config, name):
    require(re.fullmatch("pf-edge-[0-9a-f]{12}", name), "unexpected cluster name")
    expected = "kind-" + name
    cfg = yaml.safe_load(config.read_bytes())
    (cluster,) = cfg["clusters"]
    (context,) = cfg["contexts"]
    (user,) = cfg["users"]
    require(
        cfg["current-context"] == context["name"] == user["name"] == cluster["name"] == expected
        and context["context"]["cluster"] == context["context"]["user"] == expected,
        "unexpected local kubeconfig identity",
    )
    require(
        set(user["user"]) == {"client-certificate-data", "client-key-data"}
        and set(cluster["cluster"]) == {"certificate-authority-data", "server"},
        "unexpected auth or endpoint configuration",
    )
    binding = run("docker", "port", name + "-control-plane", "6443/tcp")
    require(
        re.fullmatch(r"127[.]0[.]0[.]1:[0-9]+", binding)
        and cluster["cluster"]["server"] == "https://" + binding,
        "API not bound to this kind node on loopback",
    )
    require(
        run("docker", "port", name + "-control-plane") == "6443/tcp -> " + binding,
        "unexpected published node ports",
    )
    return ["kubectl", "--kubeconfig", str(config), "--context", expected]


@contextlib.contextmanager
def cluster(tmp, name):
    kind = download_kind(tmp)
    cfg = tmp / "cluster.conf"
    node = name + "-control-plane"
    require(name not in run(kind, "get", "clusters").splitlines(), "name already in use")
    network = run("docker", "network", "create", "--driver", "bridge", name)
    config = {
        "kind": "Cluster",
        "apiVersion": "kind.x-k8s.io/v1alpha4",
        "networking": {"apiServerAddress": "127.0.0.1", "apiServerPort": 0},
        "nodes": [{"role": "control-plane", "image": NODE}],
    }
    args = ["cluster", "--name", name, "--kubeconfig", str(cfg)]
    try:
        run(
            kind,
            "create",
            *args,
            "--config",
            "-",
            "--wait",
            "140s",
            data=json.dumps(config),
            timeout=360,
        )
        k = verify_target(cfg, name)
        require(run(*k, "get", "nodes", "-o", "name") == "node/" + node, "unexpected node")
        yield k
    finally:
        run(kind, "delete", *args)
        run("docker", "network", "rm", network)
        require(
            not run("docker", "ps", "-aq", "--filter", "label=io.x-k8s.kind.cluster=" + name),
            "disposable kind container still exists",
        )
        print("Deleted isolated cluster and bridge.", flush=True)
