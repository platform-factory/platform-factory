"""Shared authorization and baseline for one disposable management installation."""

import os
import secrets
from datetime import UTC, datetime

from . import (
    cloud,
    config,
    dispatch,
    doctor,
    github,
    release,
    retained,
    runfiles,
    state,
)
from .release import Problem, digest, encoded, require

DISABLED = "disabled_manually"
BOOT = "platform-bootstrap"


def profile(cfg, info):
    # The approved operator records the independently observed cluster ID after core.
    normalized = {**cfg, "clusters": {**cfg["clusters"], "management": None}}
    return digest(encoded([normalized, info["guide"], info["revisions"]]))


def check_window(cfg, info, now):
    checks = [r for r in doctor.local(cfg, info, now) if r["id"].startswith("budget.")]
    require(
        len(checks) == 3 and all(r["status"] == "pass" for r in checks),
        "Review dates, cost, cleanup owner and the current approved budget window.",
    )
    require(
        "production" not in cfg["environments"]
        and not cfg["clusters"]["development"]
        and not cfg["clusters"]["staging"],
        "Only a disposable management installation before workload activation is supported.",
    )


def workflow(ctx, allowed):
    g = ctx["config"]["github"]
    path = f"repos/{g['owner']}/{BOOT}"
    github.expect_identity(github.gh(path), g, BOOT)
    workflow = github.gh(path + "/actions/workflows/management.yml")
    require(
        workflow["state"] in allowed
        and workflow["path"] == ".github/workflows/management.yml",
        "Disable the management workflow before baseline, access removal or retirement.",
    )
    # Inspect the complete management history instead of assuming the
    # first page contains all work. The dedicated management workflow is manual.
    base = path + "/actions/workflows/management.yml/runs?per_page=100"
    page = 1
    total = None
    while True:
        rows = github.gh(base + "&page=" + str(page))
        if total is None:
            total = rows["total_count"]
        require(total == rows["total_count"], "Management workflow history changed.")
        require(
            all(r["status"] == "completed" for r in rows["workflow_runs"]),
            "Wait for all management workflow runs before proceeding.",
        )
        if page * 100 >= rows["total_count"]:
            require(
                len(rows["workflow_runs"]) == rows["total_count"] - (page - 1) * 100,
                "Incomplete workflow inventory.",
            )
            break
        require(
            len(rows["workflow_runs"]) == 100, "Missing management workflow history."
        )
        page += 1
    return {"id": workflow["id"], "state": workflow["state"]}


def cloud_identity(ctx):
    cfg = ctx["config"]["gcp"]
    api = ctx["reader"]
    org = "organizations/" + cfg["organizationId"]
    cloud._operator(api, cfg["account"])
    cloud._organization(api, org, cfg["domain"])
    _, name = cloud._project(api, org, ctx["project"], cfg["folderId"])
    return name.split("/")[1]


def foundation(ctx):
    """Compare retained prerequisites without writing credentials or account IDs."""
    reader, gcp = ctx["reader"], ctx["config"]["gcp"]
    project = "projects/" + ctx["number"]
    _, billing = cloud._billing(
        reader, "organizations/" + gcp["organizationId"], ctx["project"]
    )
    services = cloud._services(reader, project)
    require(len(services) == 2, "Missing management services.")
    require(
        isinstance(cloud._bucket(reader, gcp, project), str),
        "Missing private bucket access.",
    )
    cloud._service_account(reader, ctx["project"], "pf-deployer")
    sa = reader.read(
        cloud.IAM
        + "projects/"
        + ctx["project"]
        + "/serviceAccounts/pf-deployer@"
        + ctx["project"]
        + ".iam.gserviceaccount.com"
    )
    return {
        "billingSHA256": digest(billing.encode()),
        "services": sorted(services[1]),
        "deployerID": sa["uniqueId"],
        "policiesSHA256": retained.policies(ctx),
    }


def bootstrap(ctx, wf):
    cfg, pins = ctx["config"], ctx["info"]["revisions"]
    g = cfg["github"]
    owner = github.gh("orgs/" + g["owner"])
    require(
        str(owner["id"]) == g["ownerId"]
        and owner["login"] == g["owner"]
        and owner["plan"]["name"]
        in ("team", "business", "enterprise", "business_plus"),
        "Verify the organization and GitHub Team or higher.",
    )
    head = github.main_head(cfg, BOOT, pins)
    dispatch.settings(
        cfg, pins, workflow_state=wf["state"], project_number=ctx["number"]
    )
    return head


def check_local(ctx):
    require(
        config.load(ctx["config_path"]) == ctx["config"]
        and release.pins() == ctx["info"]["revisions"]
        and release.git("platform-factory", "rev-parse", "HEAD")
        == ctx["info"]["guide"],
        "Release or profile changed during the operation.",
    )


def capture(ctx):
    from . import access, retire_core

    check_window(ctx["config"], ctx["info"], ctx["start"])
    require(
        not ctx["config"]["clusters"]["management"],
        "Take the baseline before creating GKE.",
    )
    wf = workflow(ctx, {DISABLED})
    head = bootstrap(ctx, wf)
    require(
        access.run(ctx, "status", None)["clean"],
        "Start without existing direct deployer permissions in the management project.",
    )
    data = state.inventory(ctx)
    require(not data["live"], "A new disposable run requires no live Terraform state.")
    record = {
        "version": 1,
        "run": ctx["run_id"],
        "start": ctx["start"].isoformat(),
        "project": ctx["project"],
        "number": ctx["number"],
        "workflow": wf["id"],
        "head": head,
        "actionsSHA256": retained.actions(ctx),
        "profile": profile(ctx["config"], ctx["info"]),
        "state": data,
        "foundation": foundation(ctx),
        "resources": retire_core.baseline(ctx),
    }
    require(
        wf == workflow(ctx, {DISABLED}) and data == state.inventory(ctx),
        "Management activity changed during baseline capture.",
    )
    check_local(ctx)
    sha = digest(encoded(record))
    runfiles.save(ctx["directory"] / "baseline.json", {"record": record, "sha256": sha})
    return {
        "operation": "baseline",
        "run": ctx["run_id"],
        "project": ctx["project"],
        "sha256": sha,
        "hostedChanges": False,
        "state": state.snapshot(data),
    }


def check_retained(ctx, wf, *, restore=True):
    record = ctx["baseline"]
    require(
        wf["id"] == record["workflow"] and bootstrap(ctx, wf) == record["head"],
        "Protected bootstrap workflow or head changed.",
    )
    if restore:
        require(
            retained.actions(ctx) == record["actionsSHA256"],
            "Restore the bootstrap Actions policy recorded before provisioning.",
        )
    require(
        foundation(ctx) == record["foundation"],
        "Retained billing, services, bucket access or deployment identity changed.",
    )


def resume(ctx, args):
    from . import access

    directory = ctx["directory"]
    doc = runfiles.load(directory / "baseline.json")
    record = doc["record"]
    require(
        doc["sha256"] == digest(encoded(record))
        and record["version"] == 1
        and record["project"] == ctx["project"]
        and record["number"] == ctx["number"]
        and record["profile"] == profile(ctx["config"], ctx["info"]),
        "Different installation, project, release or baseline.",
    )
    ctx.update(
        start=datetime.fromisoformat(record["start"]),
        run_id=record["run"],
        baseline_sha=doc["sha256"],
        baseline=record,
    )
    revoke = args.command == "access" and args.stage in {"off", "status"}
    grant = args.command == "access" and not revoke
    if grant:
        require(
            not (directory / "retirement.json").exists(),
            "Retirement has already begun.",
        )
        check_window(ctx["config"], ctx["info"], datetime.now(UTC))
    if args.command == "access" and args.stage == "status":
        require(args.approve is None, "Access status is read-only.")
        return {
            **access.run(ctx, "status", None),
            "operation": "access",
            "result": "status",
        }
    allowed = {DISABLED, "active"} if grant else {DISABLED}
    wf = workflow(ctx, allowed)
    require(wf["id"] == record["workflow"], "Management workflow replaced.")
    if not revoke:
        check_retained(ctx, wf, restore=not grant)
    current = None if revoke else state.since_baseline(ctx, record["state"])

    def fence():
        require(
            workflow(ctx, allowed) == wf and cloud_identity(ctx) == ctx["number"],
            "Operator, workflow or project identity changed.",
        )
        if current is not None:
            require(
                state.inventory(ctx) == current,
                "State changed. Review any concurrent writer.",
            )
        if grant:
            check_window(ctx["config"], ctx["info"], datetime.now(UTC))
            require(
                github.gh(
                    "repos/"
                    + ctx["config"]["github"]["owner"]
                    + "/"
                    + BOOT
                    + "/branches/main"
                )["commit"]["sha"]
                == record["head"],
                "Protected head changed.",
            )

    ctx["fence"] = fence
    if current is not None:
        ctx["gitops_started"] = any(
            k.startswith(state.GITOPS + "#") and k not in record["state"]["generations"]
            for k in current["generations"]
        )
    check_local(ctx)
    if args.command == "access":
        result = access.run(ctx, args.stage, args.approve)
        return {**result, "operation": "access", "result": result["operation"]}
    from . import retirement

    require(
        access.run(ctx, "status", None)["clean"],
        "Review pf access --stage status and remove temporary grants with --stage off first.",
    )
    access_path = directory / "access.json"
    if access_path.exists() or access_path.is_symlink():
        journal = runfiles.load(access_path)
        if "managedAddons" in journal:
            ctx["managed_addons"] = journal["managedAddons"]
        elif any(event["stage"] == "gitops" for event in journal["events"]):
            raise Problem(
                "Missing original GKE add-on inventory in the access journal."
            )
    return retirement.run(ctx, current, args.state, args.approve)


def execute(args, cfg, info, roots):
    """Require explicit live operations. A preview never calls a provider write."""
    require(args.live, "Lifecycle commands require --live.")
    require(
        not any(k.startswith("CLOUDSDK_API_ENDPOINT_OVERRIDES_") for k in os.environ),
        "Use standard provider endpoints.",
    )
    require(
        cfg["gcp"]["organizationId"]
        and cfg["gcp"]["account"]
        and cfg["github"]["ownerId"]
        and cfg["github"]["repositories"][BOOT],
        "Set the authenticated operator and numeric owner, repo and organization IDs.",
    )
    start = datetime.now(UTC)
    try:
        reader = cloud._connect(cfg["gcp"]["account"])
        with reader.session:
            ctx = {
                "config": cfg,
                "config_path": args.config,
                "info": info,
                "roots": roots,
                "reader": reader,
                "project": cfg["gcp"]["managementProject"],
                "start": start,
                "run_id": secrets.token_hex(16),
            }
            ctx["number"] = cloud_identity(ctx)
            creating = args.command == "baseline"
            with runfiles.locked(args.run_dir, create=creating) as directory:
                ctx["directory"] = directory
                if creating:
                    return capture(ctx)
                return resume(ctx, args)
    except Problem:
        raise
    except Exception as exc:
        raise Problem(
            "Management check or operation incomplete. Check operator, project, private repository, workflow, credentials and the run receipts before retrying."
        ) from exc
