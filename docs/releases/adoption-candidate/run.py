"""Exercise the local installation from an independent fixture. No hosted calls."""

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import ROOT, distinct, git, require, verify

MANAGEMENT = ROOT / "platform-management"
FLEET = ROOT / "platform-config/fleet/dev"
sys.path[:0] = [
    str(MANAGEMENT / "apps/files"),
    str(ROOT / "platform-domains"),
    str(ROOT / "platform-workflows"),
]
import child
import plan
import runner
from registry.adoption import register
from trusted_build.enroll import enroll, resolve_local
from trusted_build.plan import registration


def render(chart, values, files=()):
    helm = os.environ.get("HELM", "helm")
    args = [helm, "template", "trial", chart, "--namespace", "argocd"]
    for name in files:
        args.extend(["-f", chart / name])
    raw = subprocess.check_output(
        [*args, "-f", "-"],
        input=json.dumps(values),
        text=True,
        timeout=45,
        env={"PATH": os.environ["PATH"], "KUBECONFIG": os.devnull},
    )
    return [row for row in yaml.safe_load_all(raw) if row]


def check_source(app, owner, repository, revision):
    spec = app["spec"]
    source = spec["source"]
    require(
        "sources" not in spec
        and "automated" not in spec.get("syncPolicy", {})
        and source["repoURL"].removesuffix(".git")
        == f"https://github.com/{owner}/{repository}"
        and source["targetRevision"] == revision
        and plan.pin(revision),
        "Unexpected controller source, revision or sync mode",
    )
    return source["repoURL"]


def replay(batches):
    """Exercise the existing writer against disposable, immediately ready objects."""
    objects = {}

    def memory(obj, create=False):
        key = (obj["kind"], obj["metadata"]["name"])
        if create:
            require(key not in objects, "Duplicate resource on replay")
            objects[key] = copy.deepcopy(obj)
            objects[key]["metadata"]["generation"] = 1
            objects[key]["status"] = {
                "observedGeneration": 1,
                "conditions": [{"type": "Ready", "status": "True"}],
            }
        return objects.get(key)

    for _ in range(2):
        runner.preflight(batches, memory)
        for _, rows in batches:
            runner.reconcile(rows, time.monotonic() + 20, api=memory)
    require(len(objects) == sum(len(rows) for _, rows in batches), "Incomplete replay")
    return set(objects)


def builds(folder, fixture, snapshot, pins):
    owner, number = fixture["organization"], fixture["ownerId"]
    index = enroll(
        snapshot["bindings"],
        organization=owner,
        owner_id=number,
        project=fixture["artifactProject"],
        number=fixture["artifactNumber"],
        registry_revision=fixture["registryRevision"],
    )
    path = folder / "registrations.json"
    path.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n")
    result = {}
    for binding in snapshot["bindings"]:
        name = binding["name"]
        source = folder / name
        revision = git(source, "rev-parse", "HEAD")
        context = folder / "contexts" / name
        recipe, info = resolve_local(
            path,
            binding,
            owner_id=number,
            source=source,
            revision=revision,
            workflow_revision=pins["platform-workflows"],
            context=context,
        )
        entry = "server.py" if binding["profile"] == "http" else "main.py"
        require(
            info["source"] == revision
            and info["profile"] == binding["profile"]
            and info["domain"] == binding["domain"]
            and info["builder"].startswith(owner + "/")
            and (context / entry).read_bytes() == (source / entry).read_bytes(),
            "Wrong build inputs",
        )
        try:
            registration(
                index, binding["repository"], binding["repositoryId"], str(number)
            )
        except ValueError:
            pass
        else:
            raise ValueError("Local enrollment accepted by hosted reader")
        result[name] = {
            "source": revision,
            "recipe": recipe.name,
            "builder": info["builder"],
            "domain": binding["domain"],
            "repositoryId": binding["repositoryId"],
        }
    return index, result


def check_jobs(request, management_values, slug):
    """Exercise the real chart including active hooks, with request data only in a temporary copy."""
    with tempfile.TemporaryDirectory() as tmp:
        chart = Path(tmp) / "apps"
        shutil.copytree(MANAGEMENT / "apps", chart)
        (chart / "files" / (slug + ".json")).write_text(json.dumps(request) + "\n")
        docs = render(chart, management_values)
    jobs = [obj for obj in docs if obj["kind"] == "Job"]
    expected = (
        set()
        if slug == "prod"
        else {"environment-writer-" + slug, "child-installer-" + slug}
    )
    require(
        len(jobs) == len(expected)
        and {j["metadata"]["name"] for j in jobs} == expected,
        "Unrequested jobs or missing bootstrap jobs",
    )
    for job in jobs:
        (container,) = job["spec"]["template"]["spec"]["containers"]
        variables = {v["name"]: v["value"] for v in container["env"]}
        require(
            variables["GIT_OWNER"] == management_values["gitOwner"]
            and variables["TARGET_ENVIRONMENT"] == request["environment"]
            and variables["MANAGEMENT_PROJECT"]
            == management_values["managementProject"],
            "Job owner, environment or management target mismatch",
        )
    (config,) = [
        obj["data"]
        for obj in docs
        if obj["kind"] == "ConfigMap" and obj["metadata"]["name"] == "environment-plan"
    ]
    require(
        json.loads(config[slug + ".json"]) == request,
        "Request did not reach the planner",
    )
    return sorted(expected)


def environment(
    env, fixture, snapshot, pins, registered, management, management_values
):
    slug = plan.TARGETS[env]
    prefix = fixture["projectPrefix"]
    owner = management_values["gitOwner"]
    require(owner == snapshot["gitOwner"], "Owner mismatch")
    prod = env == "production"
    cfg = plan.load(MANAGEMENT / "settings.example.json")
    cfg.update(
        enabled=True,
        projectPrefix=prefix,
        environment=env,
        registry=snapshot,
        installerExpiresAt=(dt.datetime.now(dt.UTC) + dt.timedelta(hours=2)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        groups={
            d["ownerGroup"]: d["name"] + "@example.org" for d in snapshot["domains"]
        },
        fleetRevision=pins["platform-config"],
    )
    request = plan.load(plan.HERE / (slug + ".json"))
    request.update(
        enabled=True,
        bootstrap=not prod,
        domainRevision=fixture["registryRevision"],
        registryDigest=fixture["registryDigest"],
        managementTarget=hashlib.sha256(management.encode()).hexdigest(),
    )
    jobs = check_jobs(request, management_values, slug)
    steps = list(
        plan.batches(cfg, request, management_values["installerEmail"], management)
    )
    rows = [row for _, items in steps for row in items]
    admins = [
        row
        for row in rows
        if row.get("spec", {}).get("role") == "roles/container.admin"
    ]
    require(len(admins) == (0 if prod else 1), "Unexpected installer grants")
    keys = replay(steps)
    teams = {r["domain"] for r in fixture["workloads"]}
    expected = {name: f"{prefix}-{slug}-{name}" for name in teams}
    host = f"{prefix}-{slug}-platform"
    projects = {row["metadata"]["name"] for row in rows if row["kind"] == "Project"}
    attached = {
        row["spec"]["projectRef"]["name"]
        for row in rows
        if row["kind"] == "ComputeSharedVPCServiceProject"
    }
    clusters = [
        row["metadata"]["name"] for row in rows if row["kind"] == "ContainerCluster"
    ]
    require(
        projects == set(expected.values()) | {host}
        and attached == set(expected.values())
        and clusters == [slug + "-primary"],
        "Environment topology mismatch",
    )
    root = child.root(cfg, "trial-" + slug)
    sources = {
        "workload-root": check_source(
            root, owner, "platform-config", pins["platform-config"]
        )
    }
    helm = root["spec"]["source"]["helm"]
    args = helm.get("valueFiles", [])
    values = helm["valuesObject"]
    require(
        values["platformProjectId"] == host
        and {r["name"]: r["projectId"] for r in values["approvedDomains"]} == expected,
        "Incorrect handoff",
    )
    initial = render(FLEET, values, args)
    require(not any(r["kind"] == "Application" for r in initial), "Implicit release")
    require(
        {r["metadata"]["name"] for r in initial if r["kind"] == "Namespace"} == teams,
        "Missing team namespace",
    )
    # These release rows only exercise Helm routing. Digests are synthetic, never pushed.
    releases = []
    for b in snapshot["bindings"]:
        name = b["name"]
        digest = hashlib.sha256(
            ("offline:" + registered[name]["source"]).encode()
        ).hexdigest()
        releases.append(
            {
                "environment": env,
                "domain": b["domain"],
                "name": name,
                "profile": b["profile"],
                "repositoryId": b["repositoryId"],
                "revision": registered[name]["source"],
                "approved": True,
                "image": f"us-central1-docker.pkg.dev/{fixture['artifactProject']}/pf-approved-{slug}/{name}@sha256:{digest}",
            }
        )
    controllers = {
        "environment": env,
        "observabilityRevision": pins["platform-config"],
        "secretsRevision": pins["platform-config"],
    }
    selected = render(
        FLEET, dict(values, releases=releases, controllers=controllers), args
    )
    apps = {r["metadata"]["name"]: r for r in selected if r["kind"] == "Application"}
    require(len(apps) == len(releases) + 2, "Unexpected application inventory")
    for row in releases:
        app = apps.pop(row["domain"] + "-" + row["name"])
        require(
            app["spec"]["destination"]["namespace"] == row["domain"]
            and app["spec"]["source"]["path"] == "k8s/" + slug,
            "Wrong deployment target",
        )
        sources[row["name"]] = check_source(app, owner, row["name"], row["revision"])
    for name, app in apps.items():
        sources[name] = check_source(
            app, owner, "platform-config", pins["platform-config"]
        )
    return {
        "projects": sorted(projects),
        "cluster": clusters[0],
        "domainProjects": expected,
        "namespaces": sorted(teams),
        "objects": len(rows),
        "duplicateCreatesOnReplay": 0,
        "gitSources": sources,
        "automaticSync": False,
        "planOnly": prod,
        "renderedHooksOnly": jobs,
        "installerGrantsInPlan": len(admins),
    }, keys


def run(fixture, pins):
    owner, number = fixture["organization"], fixture["ownerId"]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        snapshot = register(
            folder, organization=owner, owner_id=number, entries=fixture["workloads"]
        )
        require(
            snapshot["revision"] == fixture["registryRevision"]
            and plan.registry_digest(snapshot) == fixture["registryDigest"],
            "Unexpected trial snapshot",
        )
        index, registered = builds(folder, fixture, snapshot, pins)
        require(
            set(registered) == {r["name"] for r in fixture["workloads"]},
            "Enrollment incomplete",
        )
        mgmt = fixture["projectPrefix"] + "-mgmt"
        seed = {
            "managementProject": mgmt,
            "kccEmail": f"pf-management-kcc@{mgmt}.iam.gserviceaccount.com",
            "installerEmail": f"pf-child-installer@{mgmt}.iam.gserviceaccount.com",
            "githubOwner": owner,
            "managementRevision": pins["platform-management"],
        }
        bootstrap = ROOT / "platform-bootstrap/management/gitops/charts/management-root"
        (root,) = [r for r in render(bootstrap, seed) if r["kind"] == "Application"]
        source = check_source(
            root, owner, "platform-management", pins["platform-management"]
        )
        values = root["spec"]["source"]["helm"]["valuesObject"]
        require(
            not any(r["kind"] == "Job" for r in render(MANAGEMENT / "apps", values)),
            "Unexpected installed bootstrap hooks",
        )
        plans, seen = {}, set()
        for env in ("development", "staging", "production"):
            plans[env], keys = environment(
                env, fixture, snapshot, pins, registered, mgmt, values
            )
            require(not (keys & seen), "Cross-environment object collision")
            seen.update(keys)
        return {
            "organization": owner,
            "registryRevision": snapshot["revision"],
            "registryDigest": plan.registry_digest(snapshot),
            "managementSource": source,
            "plans": plans,
            "resolvedBuilds": registered,
        }, index


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--preview-registry",
        action="store_true",
        help="Print the generated test registry and proposed pins for review only",
    )
    cli.add_argument("--output", type=Path, help="New local evidence directory")
    cli.add_argument(
        "--fixture", type=Path, default=HERE / "fixtures/booking-messaging.json"
    )
    args = cli.parse_args()
    pins = verify()
    fixture = json.loads(args.fixture.read_bytes(), object_pairs_hook=distinct)
    if args.preview_registry:
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = register(
                Path(tmp),
                organization=fixture["organization"],
                owner_id=fixture["ownerId"],
                entries=fixture["workloads"],
            )
        print(
            json.dumps(
                {
                    "snapshot": snapshot,
                    "registryRevision": snapshot["revision"],
                    "registryDigest": plan.registry_digest(snapshot),
                },
                indent=2,
            )
        )
        return
    report, index = run(fixture, pins)
    require(verify() == pins, "Source changed during test")
    report.update(
        scope="Offline only. Synthetic host, people and cloud responses. No images pushed.",
        companions=pins,
        productionEnabled=False,
        hostedEnrollment=False,
    )
    data = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / "observations.json").write_text(data)
        (args.output / "registrations.json").write_text(
            json.dumps(index, indent=2, sort_keys=True) + "\n"
        )
    print(data, end="")


if __name__ == "__main__":
    main()
