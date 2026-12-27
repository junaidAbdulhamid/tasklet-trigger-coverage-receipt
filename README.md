# Tasklet trigger coverage receipt

Independent offline synthetic prototype inspired by Tasklet's event-driven agents. The [Dec 8, 2026 changelog](https://tasklet.ai/changelog) announces automations triggered by supported MCP connection events. Tasklet does not supply the manifest used here. This is not an integration, a verified product limitation, or a bug report.

## Run

Python 3.9+ standard library, no services or credentials.

```sh
python -m unittest -v
python main.py demo.json
```

The fictitious library expects four event occurrences to start inventory reviews. There are four successful run records, yet only one correctly covered occurrence: east E-101 is complete; east E-102 is represented twice; east E-103 was handled under an older revision; west E-101 is absent even though east has an event with the same identifier. Output HOLD, 1/4 READY.

## Input and output

The expected list declares which occurrences ought to have run as tuples of connection ID, provider event ID and automation ID; each has a trigger revision. Run records have those same identities plus the actual revision, globally unique logical run ID and final status (succeeded, failed or pending). IDs are opaque nonempty strings. Different attempts of a single logical run should be collapsed into one latest record upstream; this tool expects that normalized snapshot, not a status history.

The tool groups by the full tuple, checks revision equality, then requires exactly one matching successful current logical run and no stale-revision runs. Identical repeated observations for the same run ID are counted once; conflicting snapshots for one run ID are input errors. Any unanticipated run causes an overall hold even if all expected occurrences are covered.

Exit 0 READY, exit 1 valid HOLD, exit 2 malformed/unreadable input. This is merely a strict policy for the supplied synthetic fixture.

## Limitations

The input is assumed to contain the caller's complete expected occurrence ledger for a closed observation window and the latest observations. We cannot prove that the triggering service emitted every event, a run performed the correct effect, or its final status is truthful. The tool does not dispatch, retry or suppress runs, enforce idempotency, call real APIs, or establish exactly-once side effects. An absent record is not proof that a run did not happen. Any real adaptation would need a documented event-identity contract and reliable outcome evidence.

Sources checked Dec 27, 2026: [YC P26 profile](https://www.ycombinator.com/companies/tasklet-2), [Tasklet changelog](https://tasklet.ai/changelog), [product guide](https://tasklet.ai/learn/guide).
