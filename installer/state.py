"""Versioned management state. Only object metadata is written to operator receipts."""

from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from . import cloud
from .release import digest, encoded, require

CORE = "management/core/default.tfstate"
GITOPS = "management/gitops/default.tfstate"
STATES = (GITOPS, CORE)
OBJECTS = {*STATES, *(k.removesuffix("tfstate") + "tflock" for k in STATES)}


def bucket(ctx):
    name = ctx["config"]["gcp"]["stateBucket"]
    require(name == ctx["project"] + "-state", "Wrong state bucket name.")
    return cloud.STORAGE + quote(name, safe="")


def protections(ctx):
    reader = ctx["reader"]
    name = ctx["project"] + "-state"
    data = reader.read(
        bucket(ctx),
        fields="name,projectNumber,location,versioning,iamConfiguration,timeCreated",
    )
    iam = data["iamConfiguration"]
    require(
        data["name"] == name
        and str(data["projectNumber"]) == ctx["number"]
        and data["location"].lower() == ctx["info"]["region"]
        and data["versioning"].get("enabled") is True
        and iam["uniformBucketLevelAccess"]["enabled"] is True
        and iam["publicAccessPrevention"] == "enforced",
        "A private, uniform, versioned regional management bucket is required.",
    )
    return data["timeCreated"]


def inventory(ctx):
    """Detect locks, unknown data, missing versions, and unreviewed concurrent writes."""
    created = protections(ctx)
    history = {}
    live = {}
    count = 0
    for row in ctx["reader"].pages(
        bucket(ctx) + "/o",
        "items",
        versions="true",
        fields="items(name,generation,size,timeCreated,timeDeleted),nextPageToken",
    ):
        name, gen = row["name"], str(row["generation"])
        require(
            name in OBJECTS and gen.isdigit(),
            "Unexpected object in the dedicated management bucket.",
        )
        key = name + "#" + gen
        require(key not in history, "Repeated object generation.")
        count += int(row["size"])
        history[key] = [str(row["size"]), row["timeCreated"]]
        if not row.get("timeDeleted"):
            require(
                name in STATES and name not in live,
                "Active Terraform lock or ambiguous live state. Wait for writers.",
            )
            live[name] = gen
    return {
        "bucketCreated": created,
        "generations": history,
        "bytes": count,
        "live": live,
    }


def since_baseline(ctx, previous):
    obs = inventory(ctx)
    rows = obs["generations"]
    require(
        obs["bucketCreated"] == previous["bucketCreated"]
        and not previous["live"]
        and all(rows.get(k) == v for k, v in previous["generations"].items()),
        "The bucket was replaced or prior history changed.",
    )
    latest = min(
        datetime.fromisoformat(ctx["config"]["budget"]["stopAtUTC"]),
        datetime.now(UTC) + timedelta(seconds=30),
    )
    for key, (_, created) in rows.items():
        if key in previous["generations"]:
            continue
        require(
            ctx["start"] <= datetime.fromisoformat(created) <= latest,
            "State is outside this run.",
        )
    for name, gen in obs["live"].items():
        require(
            name + "#" + gen not in previous["generations"],
            "A prior generation became active.",
        )
    return obs


def snapshot(obs):
    return {
        "bucketCreated": obs["bucketCreated"],
        "live": dict(obs["live"]),
        "versions": len(obs["generations"]),
        "historySHA256": digest(encoded(obs["generations"])),
        "bytes": obs["bytes"],
    }


def read_state(ctx, obs, name):
    require(name in STATES, "Unknown state component.")
    gen = obs["live"].get(name)
    if gen is None:
        return None
    data = ctx["reader"].read(
        bucket(ctx) + "/o/" + quote(name, safe=""), alt="media", generation=gen
    )
    require(
        data["version"] == 4
        and data.get("lineage")
        and type(data["serial"]) is int
        and data["serial"] >= 0
        and isinstance(data.get("resources"), list),
        "Unrecognized Terraform state.",
    )
    return data


def _dynamic(field):
    # Terraform stores dynamic attributes with cty type information in raw v4 state.
    return field["value"] if set(field) == {"value", "type"} else field


def release_names(ctx, data):
    if data is None:
        return set()
    names = {"argocd": "argo-cd", "root": "management-root"}
    seen = set()
    remote = False
    for item in data["resources"]:
        require(not item.get("module"), "Unexpected GitOps module.")
        if (
            item["mode"] == "data"
            and item["type"] == "terraform_remote_state"
            and item["name"] == "core"
        ):
            require(
                not remote and len(item["instances"]) == 1,
                "Ambiguous core state reference.",
            )
            attrs = item["instances"][0]["attributes"]
            require(
                attrs["backend"] == "gcs"
                and attrs.get("workspace") in (None, "default")
                and _dynamic(attrs["config"])
                == {
                    "bucket": ctx["config"]["gcp"]["stateBucket"],
                    "prefix": "management/core",
                }
                and _dynamic(attrs["outputs"])["project_id"] == ctx["project"],
                "GitOps references a different core state.",
            )
            remote = True
            continue
        require(
            item["mode"] == "managed"
            and item["type"] == "helm_release"
            and item["name"] in names,
            "Unrelated object in management GitOps state.",
        )
        for row in item["instances"]:
            a = row["attributes"]
            name = names[item["name"]]
            require(
                not row.get("deposed")
                and name not in seen
                and a["name"] == name
                and a["namespace"] == "argocd"
                and (
                    (
                        name == "argo-cd"
                        and a["chart"] == "argo-cd"
                        and a["repository"] == "https://argoproj.github.io/argo-helm"
                        and a["version"] == "10.2.2"
                    )
                    or (
                        name == "management-root"
                        and a["chart"]
                        in ("./charts/management-root", "charts/management-root")
                        and not a.get("repository")
                        and a.get("version") in ("0.1.0", None, "")
                    )
                ),
                "Unexpected Helm release identity.",
            )
            seen.add(name)
    require(not seen or remote, "Missing core state reference in GitOps state.")
    return seen


def archive(ctx, name, generation):
    """Omit generation from the target. The precondition applies to the live object."""
    require(name in STATES and generation.isdigit(), "Unexpected state archive target.")
    protections(ctx)
    response = ctx["reader"].session.delete(
        bucket(ctx) + "/o/" + quote(name, safe=""),
        params={"ifGenerationMatch": generation},
        allow_redirects=False,
        timeout=30,
    )
    require(
        response.status_code == 204,
        "State archive was refused. Check for a writer or retention policy.",
    )
