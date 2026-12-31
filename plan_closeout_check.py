#!/usr/bin/env python3
"""Check an inspectable agent plan can be closed out, not just stopped.

A plan is only done when every step is in a terminal state, irreversible
steps carry evidence, escalations are resolved, the audit log is sealed,
artifacts are retained, and a human other than the executor signed off.
Closing early loses the record a human needs to trust what happened.

Usage:
    python3 plan_closeout_check.py examples/closed-plan.json [--json]

Exit codes: 0 CLOSEABLE, 1 REVIEW (warnings only), 2 OPEN (blockers),
3 usage / unreadable input.
"""
import json
import sys

TERMINAL = {"completed", "skipped", "failed_handled"}
MIN_RETENTION_DAYS = 30
LONG_RETENTION_DAYS = 90


def check(plan):
    blockers, warnings = [], []

    if not isinstance(plan, dict):
        return ["plan is not a JSON object"], warnings
    if not plan.get("plan_id"):
        blockers.append("plan_id is missing")

    steps = plan.get("steps")
    if not isinstance(steps, list) or not steps:
        blockers.append("plan has no steps to close out")
        steps = []

    completed = 0
    for step in steps:
        sid = step.get("id", "<unnamed>")
        status = step.get("status")
        if status not in TERMINAL:
            blockers.append(f"step {sid} is not terminal (status={status!r})")
            continue
        if status == "completed":
            completed += 1
            if step.get("irreversible") and not step.get("evidence"):
                blockers.append(
                    f"irreversible step {sid} completed with no evidence")
            elif not step.get("evidence"):
                warnings.append(f"completed step {sid} has no evidence")
        if status == "skipped" and not step.get("reason"):
            warnings.append(f"skipped step {sid} gives no reason")
        if status == "failed_handled" and not step.get("handling"):
            blockers.append(
                f"failed step {sid} does not say how it was handled")

    for esc in plan.get("escalations", []):
        if esc.get("status") != "resolved":
            blockers.append(
                f"escalation {esc.get('id', '<unnamed>')} is "
                f"{esc.get('status')!r}, not resolved")

    if plan.get("unresolved_questions"):
        blockers.append(
            f"{len(plan['unresolved_questions'])} unresolved question(s) "
            "remain at closeout")

    audit = plan.get("audit_log") or {}
    if not audit.get("sealed"):
        blockers.append("audit log is not sealed")
    entries = audit.get("entries", 0)
    if not isinstance(entries, int) or entries < completed:
        blockers.append(
            f"audit log has {entries!r} entries for {completed} "
            "completed steps")

    for art in plan.get("artifacts", []):
        name = art.get("name", "<unnamed>")
        days = art.get("retention_days", 0)
        if not art.get("retained"):
            blockers.append(f"artifact {name} is not retained")
        elif not isinstance(days, int) or days < MIN_RETENTION_DAYS:
            blockers.append(
                f"artifact {name} retained only {days!r} days "
                f"(< {MIN_RETENTION_DAYS})")
        elif days < LONG_RETENTION_DAYS:
            warnings.append(
                f"artifact {name} retained {days} days "
                f"(< {LONG_RETENTION_DAYS})")

    signoff = plan.get("signoff") or {}
    if not signoff.get("by"):
        blockers.append("no human sign-off recorded")
    elif signoff.get("by") == plan.get("executor"):
        blockers.append("executor signed off their own plan")
    if signoff.get("by") and not signoff.get("at"):
        warnings.append("sign-off has no timestamp")

    return blockers, warnings


def verdict(blockers, warnings):
    if blockers:
        return "OPEN", 2
    if warnings:
        return "REVIEW", 1
    return "CLOSEABLE", 0


def main(argv):
    args = [a for a in argv[1:] if a != "--json"]
    as_json = "--json" in argv[1:]
    if len(args) != 1:
        print(__doc__.strip().splitlines()[-3], file=sys.stderr)
        return 3
    try:
        with open(args[0], encoding="utf-8") as fh:
            plan = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read plan: {exc}", file=sys.stderr)
        return 3

    blockers, warnings = check(plan)
    name, code = verdict(blockers, warnings)
    if as_json:
        print(json.dumps({"plan_id": plan.get("plan_id"),
                          "verdict": name,
                          "blockers": blockers,
                          "warnings": warnings}, indent=2))
    else:
        print(f"{plan.get('plan_id', '<no plan_id>')}: {name}")
        for item in blockers:
            print(f"  BLOCKER: {item}")
        for item in warnings:
            print(f"  warning: {item}")
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
