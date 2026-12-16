"""Plan, execute and resume a bounded retirement without Terraform destroy."""

from datetime import UTC, datetime
from functools import partial

from . import access, retire_core, retire_gitops, runfiles, state
from .release import Problem, require

ARCHIVE = "archive/"


def _discover(ctx, current, decision):
    # Record only immutable identifiers. Keep the state payloads in memory.
    raw = state.read_state(ctx, current, state.CORE)
    helm = state.release_names(ctx, state.read_state(ctx, current, state.GITOPS))
    cluster_id = ctx["config"]["clusters"]["management"]
    cloud = retire_core.inspect(ctx, ctx["baseline"]["resources"], raw, cluster_id)
    targets = retire_gitops.inspect(ctx, helm) if "clusters" in cloud else {}
    for key in retire_core.actions(ctx, cloud):
        targets[key] = cloud[key]
    if decision == "archive":
        for name in state.STATES:
            if name in current["live"]:
                targets[ARCHIVE + name] = current["live"][name]
    return targets, cloud


def _plan(ctx, current, decision, targets):
    return {
        "version": 1,
        "run": ctx["run_id"],
        "project": ctx["project"],
        "number": ctx["number"],
        "cluster": ctx["config"]["clusters"]["management"],
        "baselineSHA256": ctx["baseline_sha"],
        "managedAddons": ctx.get("managed_addons"),
        "stateDecision": decision,
        "state": state.snapshot(current),
        "actions": [
            {"key": key, "identity": identity} for key, identity in targets.items()
        ],
        "retain": [
            "management project and billing link",
            "private versioned bucket and historical versions",
            "preexisting identities and federation",
            "Google service agents",
            "private GitHub repositories and reader Apps",
        ],
    }


def _prefix(plan, receipt):
    """Validate the confirmed prefix before consulting a pending provider action."""
    done = receipt["completed"]
    all_keys = [r["key"] for r in plan["actions"]]
    require(
        done == all_keys[: len(done)] and len(all_keys) == len(set(all_keys)),
        "Invalid retirement journal order.",
    )
    offset = len(done)
    pending = receipt["pending"]
    if pending is not None:
        require(
            all_keys[offset : offset + 1] == [pending],
            "Pending action does not match plan.",
        )
    return all_keys, offset


def _position(plan, targets, current, receipt):
    """An interrupted request may have completed remotely. Never skip a later action."""
    all_keys, offset = _prefix(plan, receipt)
    pending = receipt["pending"]
    if pending is not None and pending not in targets:
        offset += 1
    require(
        [{"key": key, "identity": i} for key, i in targets.items()]
        == plan["actions"][offset:],
        "Live retirement targets changed. Check resource ownership and previous actions.",
    )
    expected = {**plan["state"], "live": dict(plan["state"]["live"])}
    for key in all_keys[:offset]:
        if key.startswith(ARCHIVE):
            expected["live"].pop(key.removeprefix(ARCHIVE))
    require(
        state.snapshot(current) == expected,
        "State or version history changed since approval.",
    )
    return all_keys[:offset]


def _verified(ctx):
    from . import lifecycle

    lifecycle.check_retained(ctx, lifecycle.workflow(ctx, {lifecycle.DISABLED}))
    require(
        access.run(ctx, "status", None)["clean"],
        "Check temporary access before completing retirement.",
    )
    return retire_core.verify(ctx, ctx["baseline"]["resources"])


def _apply(ctx, current, target, cloud, targets):
    if target.startswith(ARCHIVE):
        _verified(ctx)
        ctx["fence"]()
        name = target.removeprefix(ARCHIVE)
        generation = current["live"][name]
        state.archive(ctx, name, generation)
        del current["live"][name]
        return

    ctx["fence"]()
    if target.startswith("helm/") or target == "clusters":
        # Recheck live release UIDs and workloads after waiting for external reads.
        expected = {k: v for k, v in targets.items() if k.startswith("helm/")}
        owned = state.release_names(ctx, state.read_state(ctx, current, state.GITOPS))
        require(
            retire_gitops.inspect(ctx, owned) == expected,
            "Cluster contents changed immediately before retirement.",
        )
    if target.startswith("helm/"):
        retire_gitops.uninstall(ctx, target)
    else:
        return retire_core.delete(ctx, target, cloud)


def _intent(path, journal, completed, key):
    journal.update(completed=completed, pending=key)
    runfiles.save(path, journal)


def run(ctx, current, decision, approve):
    """Accept only an exact reviewed list. A retry is pinned to the original approval."""
    require(decision in {"archive", "retain"}, "Select how to retain management state.")
    path = ctx["directory"] / "retirement.json"
    existing = path.exists() or path.is_symlink()
    if existing:
        journal = runfiles.load(path)
        plan = journal["plan"]
        require(
            plan["run"] == ctx["run_id"]
            and plan["stateDecision"] == decision
            and plan["cluster"] == ctx["config"]["clusters"]["management"]
            and runfiles.keyed(ctx, plan) == journal["approval"],
            "Different retirement decision, cluster or journal.",
        )
        require(
            plan["managedAddons"] == ctx.get("managed_addons", plan["managedAddons"]),
            "The approved add-on receipt changed.",
        )
        ctx["managed_addons"] = plan["managedAddons"]
        _, offset = _prefix(plan, journal)
        ctx["removed_accounts"] = {
            row["key"]: row["identity"]
            for row in plan["actions"][:offset]
            if row["key"] in retire_core.ACCOUNTS
        }
        pending = journal["pending"]
        if pending in retire_core.ACCOUNTS:
            # A lost response is not permission to resubmit a delete. Do not
            # trust a missing list row or attempt to inspect stale account keys.
            evidence = retire_core.confirm_account_absent(
                ctx, pending, plan["actions"][offset]["identity"]
            )
            journal["accountChecks"].setdefault(pending, evidence)
    targets, cloud = _discover(ctx, current, decision)
    if existing:
        require(
            journal["pending"] not in retire_core.ACCOUNTS
            or journal["pending"] not in targets,
            "Confirmed account still in inventory. Review propagation before resuming.",
        )
    else:
        plan = _plan(ctx, current, decision, targets)
        journal = {
            "plan": plan,
            "approval": runfiles.keyed(ctx, plan),
            "completed": [],
            "pending": None,
            "accountChecks": {},
        }
    completed = _position(plan, targets, current, journal)
    ctx["fence"]()
    if approve is None:
        if "verifiedUTC" in journal:
            require(not targets, "Unexpected targets after retirement.")
            _verified(ctx)
            ctx["fence"]()
        return {
            "operation": "retire",
            "result": "verified" if "verifiedUTC" in journal else "preview",
            "plan": plan,
            "approval": journal["approval"],
            "completed": completed,
            "remaining": list(targets),
            "accountChecks": journal["accountChecks"],
            "hostedChanges": False,
        }
    require(
        approve == journal["approval"],
        "Review the exact retirement preview and supply its --approve digest.",
    )
    if not path.exists():
        runfiles.save(path, journal)
    initial = len(targets)
    while targets:
        key = next(iter(targets))
        intent = partial(_intent, path, journal, completed, key)
        try:
            if key in retire_core.ACCOUNTS:
                # A process interrupted during read-only checks has no pending
                # mutation. Persist intent immediately before submitting the DELETE.
                ctx["fence"]()
                confirmation = retire_core.delete(ctx, key, cloud, before_submit=intent)
                require(
                    confirmation and confirmation.get("confirmedAbsent") is True,
                    "Missing confirmation for account deletion.",
                )
                journal["accountChecks"][key] = confirmation
                runfiles.save(path, journal)
            else:
                intent()
                _apply(ctx, current, key, cloud, targets)
            # Prove disappearance, including unchanged history, before marking done.
            ctx["fence"]()
            targets, cloud = _discover(ctx, current, decision)
            completed = _position(plan, targets, current, journal)
            require(
                key not in targets,
                "Operation has not settled. Check the pending step and retry after propagation.",
            )
        except retire_core.AccountPrecheckFailed:
            # Only a proven non-submission or explicit refusal is retryable.
            journal.update(pending=None)
            runfiles.save(path, journal)
            raise
        except Problem:
            raise
        except Exception as exc:
            raise Problem(
                "Retirement interrupted. Review the pending action in retirement.json and preview again."
            ) from exc
        journal.update(completed=completed, pending=None)
        runfiles.save(path, journal)
    inventory = _verified(ctx)
    ctx["fence"]()
    journal.update(
        completed=completed,
        pending=None,
        inventory=inventory,
        finalState=state.snapshot(current),
        verifiedUTC=datetime.now(UTC).isoformat(),
    )
    runfiles.save(path, journal)
    return {
        "operation": "retire",
        "result": "verified",
        "project": ctx["project"],
        "completed": completed,
        "accountChecks": journal["accountChecks"],
        "inventory": inventory,
        "state": state.snapshot(current),
        "stateDecision": decision,
        "hostedChanges": bool(initial),
        "billing": "Billing link retained. Reconcile delayed charges separately.",
        "next": "Review retained live state before reuse."
        if current["live"]
        else "No live management state or lock.",
    }
