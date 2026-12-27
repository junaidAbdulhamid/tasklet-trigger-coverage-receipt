"""Offline logical trigger occurrence reconciliation; no live automation or service."""
import argparse
import json
import sys


KEY = ("connection_id", "event_id", "automation_id")


def fields(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError("unexpected or missing fields")


def identifier(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty identifier")
    return value


def match_key(value):
    return tuple(identifier(value[k]) for k in KEY)


def receipt(data):
    fields(data, ("expected", "runs"))
    expected, runs = data["expected"], data["runs"]
    if not isinstance(expected, list) or not expected or not isinstance(runs, list):
        raise ValueError("expected nonempty expected list and runs list")
    occurrences = {}
    for exp in expected:
        fields(exp, (*KEY, "trigger_revision"))
        key = match_key(exp)
        rev = identifier(exp["trigger_revision"])
        if key in occurrences:
            raise ValueError("duplicate expected occurrence")
        occurrences[key] = rev
    seen = {}
    duplicate_observations = 0
    by_occurrence = {key: [] for key in occurrences}
    unexpected = []
    for run in runs:
        fields(run, (*KEY, "trigger_revision", "run_id", "status"))
        key = match_key(run)
        identifier(run["trigger_revision"])
        rid = identifier(run["run_id"])
        if run["status"] not in ("succeeded", "failed", "pending"):
            raise ValueError("unknown run status")
        if rid in seen:
            if seen[rid] != run:
                raise ValueError("conflicting observations for run_id")
            duplicate_observations += 1
            continue
        seen[rid] = run
        if key in occurrences:
            by_occurrence[key].append(run)
        else:
            unexpected.append(rid)
    rows = []
    for key, rev in occurrences.items():
        matching = by_occurrence[key]
        current = [run for run in matching if run["trigger_revision"] == rev]
        stale = sorted(run["run_id"] for run in matching if run["trigger_revision"] != rev)
        current_ids = sorted(run["run_id"] for run in current)
        problems = []
        if stale:
            problems.append("STALE_REVISION")
        if not current:
            problems.append("MISSING_CURRENT_RUN")
        elif len(current) > 1:
            problems.append("DUPLICATE_CURRENT_RUN")
        if any(run["status"] != "succeeded" for run in current):
            problems.append("INCOMPLETE_CURRENT_RUN")
        rows.append({
            **dict(zip(KEY, key)), "expected_revision": rev,
            "current_runs": current_ids, "stale_runs": stale,
            "current_succeeded": sum(run["status"] == "succeeded" for run in current),
            "status": "READY" if not problems else "HOLD", "problems": problems,
        })
    ready = sum(row["status"] == "READY" for row in rows)
    return {"status": "READY" if ready == len(rows) and not unexpected else "HOLD",
            "ready_occurrences": ready, "total_occurrences": len(rows),
            "unique_run_records": len(seen), "duplicate_observations": duplicate_observations,
            "unexpected_runs": sorted(unexpected), "occurrences": rows}


def reject_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    args = parser.parse_args()
    try:
        with open(args.manifest, encoding="utf-8") as f:
            report = receipt(json.load(f, object_pairs_hook=reject_duplicates))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
