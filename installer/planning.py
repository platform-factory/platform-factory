"""Render from the pinned planner. Never turn a forecast into a cloud grant."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from decimal import ROUND_CEILING, Decimal
from pathlib import Path

from .release import ROOT, Problem, digest, encoded, git, outside, require

MGMT = ROOT / "platform-management/apps"
BOOT = ROOT / "platform-bootstrap/management/gitops/charts/management-root"
FLEET = ROOT / "platform-config/fleet/dev"
TARGETS = {
    "management": "platform-management",
    "development": "platform-config",
    "staging": "platform-config",
}


def helm(chart, values, files=()):
    import yaml

    tool = os.environ.get("HELM", "helm")
    args = [tool, "template", "pf", str(chart), "--namespace", "argocd"]
    for file in files:
        args.extend(["-f", str(chart / file)])
    try:
        result = subprocess.run(
            [*args, "-f", "-"],
            input=encoded(values),
            capture_output=True,
            env={"PATH": os.environ["PATH"], "KUBECONFIG": os.devnull},
            timeout=45,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        raise Problem(
            f"Helm could not render {chart.name}. Use Helm 3.19.4 and check the selected domains."
        ) from None
    return [r for r in yaml.safe_load_all(result.stdout) if r]


def estimate(budget, hosts):
    """Scenario cost excluding credits, with a single NAT address per host."""
    rates = {k: Decimal(str(v)) for k, v in budget["usd"].items()}
    hours = budget["hours"]

    def price(n):
        disk = (30 + (hosts - 1) * 100) * n
        per = (
            hosts
            * (
                rates["gkeClusterHour"]
                + rates["externalIpHour"]
                + n * (rates["e2Standard2Hour"] + rates["natNodeHour"])
            )
            + disk * rates["diskGiBMonth"] / 730
        )
        return str(
            (per * hours + Decimal(str(budget["variableAllowanceUSD"]))).quantize(
                Decimal("0.01"), rounding=ROUND_CEILING
            )
        )

    return {
        "currency": "USD",
        "hours": hours,
        "oneNodePerCluster": price(1),
        "twoNodesPerCluster": price(2),
        "limitUSD": budget["limitUSD"],
        "variableAllowanceUSD": budget["variableAllowanceUSD"],
        "rateDate": budget["rateDate"],
        "rates": budget["usd"],
        "assumptions": "Scenario only. One IP per cluster, 30 GiB management and 100 GiB per workload node, 730 hours/month. No credits deducted.",
        "exclusions": "Surge nodes, egress, NAT traffic, telemetry, CI, storage outside boot disks, DNS, taxes and retained resources beyond the window.",
    }


def chosen_registry(cfg, env):
    data = cfg["registry"]
    names = {row["name"] for row in data["domains"] if env in row["environments"]}
    return {
        "gitOwner": cfg["github"]["owner"],
        "revision": data["revision"]
        or hashlib.sha1(encoded(data), usedforsecurity=False).hexdigest(),
        "domains": [row for row in data["domains"] if row["name"] in names],
        "bindings": [row for row in data["bindings"] if row["domain"] in names],
    }


def build(cfg, pins):
    # Only import these files after verifying the companion revisions.
    sys.path.insert(0, str(MGMT / "files"))
    import child
    import plan

    require(
        Path(plan.__file__).resolve() == MGMT / "files/plan.py"
        and Path(child.__file__).resolve() == MGMT / "files/child.py",
        "Unexpected planner import.",
    )
    cloud = cfg["gcp"]
    gh = cfg["github"]
    mgmt = cloud["managementProject"]
    prefix = mgmt.removesuffix("-mgmt")
    seed = {
        "githubOwner": gh["owner"],
        "managementProject": mgmt,
        "managementRevision": pins["platform-management"],
        "autoSync": False,
        "kccEmail": f"pf-management-kcc@{mgmt}.iam.gserviceaccount.com",
        "installerEmail": f"pf-child-installer@{mgmt}.iam.gserviceaccount.com",
    }
    (root,) = (row for row in helm(BOOT, seed) if row["kind"] == "Application")
    files = {"management-root.json": root}
    management = helm(MGMT, root["spec"]["source"]["helm"]["valuesObject"])
    require(
        not any(obj["kind"] == "Job" for obj in management),
        "Unexpected active bootstrap.",
    )
    roles = [
        r
        for r in management
        if r["kind"] == "Role"
        and r["metadata"]["name"] in ("environment-writer", "child-installer")
    ]
    require(
        len(roles) == 2 and not any(r.get("rules") for r in roles),
        "Installer grants active.",
    )
    # Render all declared domains for validation, but only selected targets count.
    projects = [mgmt, cloud["artifactProject"]]
    hosts = {}
    environments = {}
    names = set(pins) | {"platform-factory"}
    ids = set(gh["repositories"].values()) - {None}
    for row in cfg["registry"]["bindings"]:
        require(
            row["name"] not in names and row["repositoryId"] not in ids,
            "Repeated workload identity.",
        )
        names.add(row["name"])
        ids.add(row["repositoryId"])
    for env, slug in plan.TARGETS.items():
        snapshot = chosen_registry(cfg, env)
        if not snapshot["domains"]:
            continue
        domains = plan.registrations(snapshot, env)
        selected = {row["ownerGroup"] for row in domains}
        local = {
            "environment": env,
            "enabled": True,
            "projectPrefix": prefix,
            "folderId": cloud["folderId"] or "10000",
            "billingAccount": "000000-000000-000000",
            "registry": snapshot,
            "groups": {k: v for k, v in cfg["groups"].items() if k in selected},
            "installerExpiresAt": "2000-01-01T00:00:00Z",
            "fleetRevision": pins["platform-config"],
        }
        plan.validate(local, active=False)
        if env not in cfg["environments"]:
            continue
        host, *team_projects = plan.project_ids(local)
        hosts[env] = host
        projects.extend([host, *team_projects])
        req = plan.load(MGMT / f"files/{slug}.json")
        req.update(
            enabled=True,
            bootstrap=env != "production",
            domainRevision=snapshot["revision"],
            registryDigest=plan.registry_digest(snapshot),
            managementTarget=digest(mgmt.encode()),
        )
        # The expiring grant is evaluated only inside the planner, never exported.
        local["installerExpiresAt"] = (
            plan.dt.datetime.now(plan.dt.UTC) + plan.dt.timedelta(hours=2)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = [
            r
            for _, items in plan.batches(local, req, seed["installerEmail"], mgmt)
            for r in items
        ]
        counts = Counter(r["kind"] for r in rows)
        require(
            counts["Project"] == 1 + len(domains)
            and counts["ComputeSharedVPCServiceProject"] == len(domains),
            "Unexpected project topology.",
        )
        require(
            env != "production"
            or not any(
                r.get("spec", {}).get("role") == "roles/container.admin" for r in rows
            ),
            "Production installer authority detected.",
        )
        app = child.root(local, cfg["clusters"].get(env) or "planning-only")
        settings = app["spec"]["source"]["helm"]
        rendered = helm(FLEET, settings["valuesObject"], settings.get("valueFiles", []))
        require(
            not any(r["kind"] == "Application" for r in rendered),
            "A new fleet implicitly selected a workload.",
        )
        require(
            sorted(r["metadata"]["name"] for r in rendered if r["kind"] == "Namespace")
            == sorted(r["name"] for r in domains),
            "Rendered namespace mismatch.",
        )
        if env != "production":
            files[env + "-root.json"] = app
        environments[env] = {
            "planOnly": env == "production",
            "host": host,
            "region": req["region"],
            "cluster": req["cluster"],
            "zone": req["zone"],
            "ranges": req["ranges"],
            "domains": dict(
                zip([r["name"] for r in domains], team_projects, strict=True)
            ),
            "registryDigest": req["registryDigest"],
            "domainRevision": cfg["registry"]["revision"],
            "managementTarget": req["managementTarget"],
            "bootstrap": False,
            "plannedObjects": len(rows),
            "byKind": dict(counts),
        }
    require(
        set(hosts) == set(cfg["environments"]) and len(projects) == len(set(projects)),
        "Missing environment or colliding project IDs.",
    )
    for key, app in files.items():
        target = key.removesuffix("-root.json")
        repo = TARGETS[target]
        spec = app["spec"]
        require(
            spec["source"]["repoURL"] == f"https://github.com/{gh['owner']}/{repo}.git"
            and spec["source"]["targetRevision"] == pins[repo]
            and "automated" not in spec.get("syncPolicy", {})
            and "sources" not in spec,
            "Unexpected controller source or automatic sync.",
        )
    clusters = 1 + len(hosts)
    info = {
        "version": 1,
        "github": gh["owner"],
        "project": mgmt,
        "region": cloud["region"],
        "zone": cloud["zone"],
        "guide": git("platform-factory", "rev-parse", "HEAD"),
        "revisions": pins,
        "configSHA256": digest(encoded(cfg)),
        "signing": dict(cfg["signing"]),
        "projects": sorted(projects),
        "hosts": hosts,
        "environments": environments,
        "managementObjects": len(management),
        "clusterCount": clusters,
        "managementRanges": dict(
            zip(
                ("nodes", "pods", "services", "master"),
                plan.MANAGEMENT_RANGES,
                strict=True,
            )
        ),
        "nodeRange": [clusters, clusters * 2],
        "vCPUPerCluster": [2, 4],
        "sources": {
            k: {
                "repository": r["spec"]["source"]["repoURL"],
                "revision": r["spec"]["source"]["targetRevision"],
                "path": r["spec"]["source"]["path"],
                "automaticSync": False,
            }
            for k, r in files.items()
        },
        "cost": estimate(cfg["budget"], clusters),
        "operator": cfg["budget"]["cleanupOwner"],
        "stopAtUTC": cfg["budget"]["stopAtUTC"],
        "cleanup": [
            "For a disposable management trial, capture pf baseline before provisioning.",
            "Stop workflow dispatches and syncs. Revoke temporary grants with pf access --stage off.",
            "Review pf retire with the saved baseline for an unused management trial. Retire activated resources separately.",
            "Reconcile billing links and delayed charges with the cleanup owner.",
        ],
        "registry": "declared" if cfg["registry"]["revision"] else "forecast only",
        "rootHashes": {name: digest(encoded(values)) for name, values in files.items()},
    }
    info["planSHA256"] = digest(encoded(info))
    return info, files


def contents(info, roots):
    return {name: encoded(v) for name, v in {**roots, "plan.json": info}.items()}


def verify_bundle(path, expected):
    path = outside(path)
    require(
        path.is_dir() and {p.name for p in path.iterdir()} == set(expected),
        "Local installation is incomplete. Use pf install in a fresh directory.",
    )
    for name, data in expected.items():
        p = path / name
        require(
            p.is_file()
            and not p.is_symlink()
            and p.stat().st_nlink == 1
            and p.stat().st_size == len(data)
            and p.read_bytes() == data,
            "Local files differ from this release or configuration. Review and stage a new directory.",
        )
    return "verified"


def install_bundle(path, expected):
    path = outside(path)
    if path.exists():
        verify_bundle(path, expected)
        return "unchanged"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".pf-", dir=path.parent))
    try:
        for name, data in expected.items():
            with (temp / name).open("xb") as output:
                os.fchmod(output.fileno(), 0o600)
                output.write(data)
        verify_bundle(temp, expected)
        require(not path.exists(), "Installation path appeared during staging.")
        temp.rename(path)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return "installed"
