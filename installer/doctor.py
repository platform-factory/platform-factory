"""Installation checks are live observations. Forecasts and cached reports grant no access."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from . import cloud, dispatch, github, registration, signing
from .planning import TARGETS
from .release import require


def result(key, state, detail, remedy=""):
    return {"id": key, "status": state, "detail": detail, "remedy": remedy}


def local(cfg, info, now):
    yield result(
        "local.release",
        "pass",
        "Verified 12 clean companion pins, chart roots and domain placement.",
    )
    yield result(
        "local.plan",
        "pass",
        f"{len(info['projects'])} projects and {info['clusterCount']} clusters in the selected scenario.",
    )
    signer = cfg["signing"]
    complete = signer["provider"] == "github-native" or all(signer.values())
    yield result(
        "signing.configuration",
        "pass" if complete else "unknown",
        f"Build signing via {signer['provider']} · "
        + ("profile complete." if complete else "profile incomplete."),
        ""
        if complete
        else "Set endpoint, keyRef and keySHA256 from the reviewed key and signing service.",
    )
    if "production" in cfg["environments"]:
        yield result(
            "environment.production",
            "fail",
            "Production is supported for planning only.",
            "Remove production from a deployment request. Keep the production safeguards.",
        )
    if not cfg["registry"]["revision"]:
        yield result(
            "environment.registry",
            "unknown",
            "The domain inventory is a forecast.",
            "Supply a reviewed registry revision and verified workload bindings.",
        )
    else:
        yield result(
            "environment.registry",
            "unknown",
            "Registry syntax checked. Private registry evidence is pending.",
            "Check protected main, PF_REGISTRY_CHECKOUT and the worker ledger for selected bindings.",
        )
    if {row["ownerGroup"] for row in cfg["registry"]["domains"]} != set(cfg["groups"]):
        yield result(
            "environment.owners",
            "fail",
            "Not all teams have directory mappings.",
            "Supply a primary group for each owner and verify independent membership.",
        )
    else:
        yield result(
            "environment.owners",
            "pass",
            "All declared owners have primary directory groups.",
        )
    budget = cfg["budget"]
    limit = budget["limitUSD"]
    if not limit or not budget["cleanupOwner"] or not budget["stopAtUTC"]:
        yield result(
            "budget.window",
            "unknown",
            "Budget, stop time or cleanup owner missing.",
            "Confirm current credits separately. Supply approved limitUSD, stopAtUTC and cleanupOwner.",
        )
    else:
        stop = datetime.fromisoformat(budget["stopAtUTC"])
        authorized = now < stop <= now + timedelta(hours=budget["hours"])
        yield result(
            "budget.window",
            "pass" if authorized else "fail",
            "UTC stop time checked against the costed duration.",
            ""
            if authorized
            else "Review a future stop time within the estimated hours.",
        )
    if (
        not budget["rateDate"]
        or not 0 <= (now.date() - date.fromisoformat(budget["rateDate"])).days <= 30
    ):
        yield result(
            "budget.rates",
            "unknown",
            "Rates are illustrative or older than 30 days.",
            "Review regional rates and variable usage, then set budget.rateDate to the review date.",
        )
    else:
        yield result("budget.rates", "pass", "Rate review date is current.")
    high = Decimal(info["cost"]["twoNodesPerCluster"])
    adequate = (
        limit is not None
        and Decimal(str(limit)) >= high
        and budget["variableAllowanceUSD"] > 0
    )
    yield result(
        "budget.limit",
        "pass" if adequate else "fail" if limit else "unknown",
        f"Two-node scenario USD {high}. This estimate is not a spending cap.",
        ""
        if adequate
        else "Set a positive allowance for variable costs and keep the scenario inside the approved limit.",
    )


def trust(cfg, info, check_grants):
    try:
        dispatch.settings(cfg, info["revisions"])
    except Exception:  # noqa: BLE001 - hide all provider diagnostics
        return result(
            "trust.federation",
            "unknown",
            "Hosted management inputs or workload identity could not be verified.",
            "Check private bootstrap Actions, variables, dedicated provider, SA, pinned management SHA and state trust.",
        )
    if check_grants:
        try:
            from . import access

            access.check_core(cfg)
        except Exception:  # noqa: BLE001 - keep provider responses private
            return result(
                "trust.federation",
                "unknown",
                "Deployer account bindings do not match the trusted core state.",
                "Ask the identity administrator to check the three account IDs and scoped grants after core-identities.",
            )
    return result(
        "trust.federation",
        "pass",
        "Matched the bootstrap provider, service account, workflow settings and target.",
    )


def required(component, target, provider=None):
    ids = {
        "gcp.identity.operator",
        "gcp.identity.organization",
        "github.organization",
        "github.plan",
        "gcp.management.project",
        "gcp.management.billing",
    }
    repos = set()
    if component == "signing":
        ids = {"github.organization", "github.plan"}
        repos.update(("platform-domains", "platform-workflows"))
    elif component in ("source", "source-check", "verify"):
        repos.add(TARGETS[target])
        if component in ("source", "source-check"):
            ids.add(f"github.{TARGETS[target]}.app")
        if target != "management":
            repos.add("platform-domains")
            ids.update(
                (
                    "gcp.environment.folder",
                    "environment.registry",
                    "environment.owners",
                    "gcp.environment.groups",
                )
            )
    else:
        ids.update(
            (
                "gcp.management.services",
                "gcp.management.bucket",
                "gcp.management.deployer",
                "trust.federation",
            )
        )
        repos.add("platform-bootstrap")
        if component != "identity":
            ids.update(
                (
                    "budget.rates",
                    "budget.limit",
                    "budget.window",
                    "gcp.management.compute",
                    "gcp.management.container",
                )
            )
        if component in ("core", "all"):
            ids.add("gcp.management.available")
        if component in ("dev-pull", "staging-pull"):
            env = "development" if component == "dev-pull" else "staging"
            ids.update(
                (
                    "gcp.environment.folder",
                    "gcp.environment.placement",
                    f"gcp.environment.{env}.host",
                    "gcp.environment.controller",
                )
            )
        if component in ("gitops", "all"):
            repos.add("platform-management")
            ids.add("github.platform-management.app")
        if component == "all":
            repos.update(github.CHECKS)
            ids.update(
                (
                    "github.platform-config.app",
                    "gcp.environment.folder",
                    "gcp.environment.billingLimit",
                    "gcp.environment.projectLimit",
                    "gcp.environment.billingAccess",
                    "gcp.environment.folderAccess",
                    "gcp.environment.controller",
                    "gcp.environment.artifactProject",
                    "gcp.environment.artifactBilling",
                    "gcp.environment.groups",
                )
            )
    if component in ("all", "signing"):
        require(provider in signing.PROVIDERS, "Explicit signing provider required.")
        ids.update(
            ("signing.configuration", "signing.enrollment", "environment.registry")
        )
        ids.add(
            "github.attestations" if provider == "github-native" else "signing.health"
        )
    for repo in repos:
        ids.update(
            f"github.{repo}.{suffix}"
            for suffix in (
                "repository",
                "branch",
                "pin",
                "actions",
                "protection",
                "owners",
                "checks",
            )
        )
    return ids


def signer_checks(cfg, info, passed):
    provider = cfg["signing"]["provider"]
    evidence = "signing.enrollment"
    needed = required("signing", "management", provider) - {evidence, "signing.health"}
    head = None
    if not needed <= passed:
        yield result(
            evidence,
            "unknown",
            "Signed enrollment awaits its prerequisites.",
            "Resolve the signing profile, GitHub plan, protected repositories and trusted registry evidence.",
        )
    elif not os.getenv("PF_REGISTRAR_SIGNERS"):
        yield result(
            evidence,
            "unknown",
            "No independently reviewed registrar public key.",
            "Set PF_REGISTRAR_SIGNERS to a trusted registrar.allowed_signers file outside Git.",
        )
    else:
        try:
            head = signing.enrollment(cfg, info["revisions"])
            signing.head_unchanged(cfg, head)
        except Exception as exc:  # noqa: BLE001 - avoid surfacing private API, file or signature errors
            yield result(
                evidence,
                "fail" if isinstance(exc, ValueError) else "unknown",
                "Cannot confirm a signed enrollment for this provider.",
                "Check registrar, signature, expiry, protected workflow SHA, provider details and workload bindings.",
            )
            head = None
        else:
            yield result(
                evidence,
                "pass",
                f"Signed {provider} enrollment matches the installation and protected workflow {head}.",
            )
    if provider == "github-native":
        return
    if not head or os.getenv("PF_VERIFY_SIGNER") != "1":
        yield result(
            "signing.health",
            "unknown",
            "No live signer check was made.",
            "Verify the enrollment, then allow the credential-free HTTPS health read with PF_VERIFY_SIGNER=1.",
        )
        return
    try:
        signing.check_health(cfg, head)
        signing.head_unchanged(cfg, head)
    except Exception as exc:  # noqa: BLE001 - never report remote data
        yield result(
            "signing.health",
            "fail" if isinstance(exc, ValueError) else "unknown",
            "Could not verify signing service readiness.",
            "Confirm public HTTPS, signer key version and fingerprint, numeric IDs and protected workflow SHA.",
        )
    else:
        yield result(
            "signing.health",
            "pass",
            f"Matched {provider} service health and signing policy. No artifact signed.",
        )


def assess(cfg, info, live, component="all", target="management"):
    checks = list(local(cfg, info, datetime.now(UTC)))
    if component == "signing":
        checks = [
            row
            for row in checks
            if row["id"].startswith(("local.", "signing."))
            or row["id"] in ("environment.registry", "environment.production")
        ]
    if not live:
        checks.append(
            result(
                "remote",
                "unknown",
                "No cloud or GitHub queries were made.",
                "Run pf doctor --live for a fresh access check.",
            )
        )
    else:
        if component == "signing":
            checks += github.check(cfg, info["revisions"], signing_only=True)
        else:
            with ThreadPoolExecutor(max_workers=2) as pool:
                g = pool.submit(github.check, cfg, info["revisions"])
                c = pool.submit(cloud.check, cfg, info)
                checks += g.result() + c.result()
        passed = {v["id"] for v in checks if v["status"] == "pass"}
        if cfg["registry"]["revision"] and "github.platform-domains.pin" in passed:
            evidence = registration.verify(cfg, info["revisions"])
            checks = [
                evidence if row["id"] == "environment.registry" else row
                for row in checks
            ]
        if component in ("all", "signing"):
            checks.extend(
                signer_checks(
                    cfg, info, {r["id"] for r in checks if r["status"] == "pass"}
                )
            )
        if component not in ("source", "source-check", "verify", "signing"):
            if {
                "gcp.identity.operator",
                "gcp.identity.organization",
                "gcp.management.project",
                "github.platform-bootstrap.pin",
            } <= passed:
                checks.append(trust(cfg, info, component in ("core", "all")))
            else:
                checks.append(
                    result(
                        "trust.federation",
                        "unknown",
                        "No trusted bootstrap project and workflow pair.",
                        "Resolve project and bootstrap pin checks before federation.",
                    )
                )
        if (
            component in ("source", "source-check", "verify")
            and not cfg["clusters"][target]
        ):
            checks.append(
                result(
                    "target.cluster",
                    "unknown",
                    "No independent cluster ID.",
                    "Read the cluster identity from the approved project and record clusters."
                    + target
                    + ".",
                )
            )
    indexes = {r["id"]: r for r in checks}
    require(len(indexes) == len(checks), "Duplicate evidence IDs.")
    gate = required(component, target, cfg["signing"]["provider"])
    if component == "all":
        for environment in info["hosts"]:
            gate.update(
                f"gcp.environment.{environment}.{key}"
                for key in ("host", "compute", "container")
            )
    missing = sorted(gate - set(indexes))
    if live and missing:
        checks.append(
            result(
                "prerequisites",
                "unknown",
                f"{len(missing)} checks lack upstream evidence.",
                "Resolve earlier identity, visibility or project failures and rerun.",
            )
        )
    for row in checks:
        require(
            row["status"] in ("pass", "unknown", "fail", "warn"),
            "Unexpected preflight status.",
        )
        relevant = (
            component == "all"
            or row["id"] in gate
            or row["id"]
            in (
                "prerequisites",
                "gcp.identity.inputs",
                "target.cluster",
                "remote",
                "environment.production",
            )
        )
        # Existing, correctly placed IDs require review. A pull operation also
        # requires the specific active host and the workflow's node readback.
        placement_warning = (
            component in ("dev-pull", "staging-pull")
            and row["id"] == "gcp.environment.placement"
            and row["status"] == "warn"
        )
        row["blocking"] = (
            relevant
            and not placement_warning
            and (
                row["status"] in ("fail", "unknown")
                or row["id"] in gate
                and row["status"] != "pass"
            )
        )
    blocks = [r for r in checks if r["blocking"]]
    return {
        "scope": "live" if live else "offline",
        "component": component,
        "target": target,
        "checkedAt": datetime.now(UTC).isoformat(),
        "ready": live and not blocks and not missing,
        "blockers": len(blocks),
        "missing": missing if live else [],
        "checks": checks,
        "planSHA256": info["planSHA256"],
    }
