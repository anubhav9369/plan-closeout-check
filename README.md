# plan-closeout-check

Check an inspectable agent plan can be **closed out**, not just stopped.

A plan is only done when:

- every step is terminal (`completed`, `skipped`, or `failed_handled`) —
  nothing left `pending`, `running`, or failed without a handling note;
- irreversible completed steps carry evidence;
- every escalation is `resolved` and no unresolved questions remain;
- the audit log is sealed, with at least one entry per completed step;
- artifacts are retained for at least 30 days (90+ preferred);
- a human other than the executor signed off.

Part of a series of small checkers for trustworthy, explainable agent
plans: inspectable steps, human approval, sandboxed and logged execution,
and an honest record at the end.

## Usage

```bash
python3 plan_closeout_check.py examples/closed-plan.json
python3 plan_closeout_check.py examples/open-plan.json --json
```

Verdicts and exit codes:

| Verdict     | Exit | Meaning                          |
|-------------|------|----------------------------------|
| `CLOSEABLE` | 0    | No blockers, no warnings         |
| `REVIEW`    | 1    | Warnings only — a human decides  |
| `OPEN`      | 2    | Blockers — do not close yet      |
| —           | 3    | Usage error / unreadable input   |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Standard library only.
