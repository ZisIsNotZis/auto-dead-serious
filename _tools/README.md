# _tools

Owner: the workspace maintainer (zisisnotzis).
Purpose: reusable project tooling that is not part of the policy SSOT.

Run `python3 -B _tools/scope.py --check` inside VIBE to verify its document links and detect nested repositories in its Git index. The check does not require any sibling checkout.

## workflows/

`workflows/` holds pi-subagents scripted workflow examples, kept because they cost tokens to regenerate and show the pattern.

They are historical: each was written for a specific past policy revision and references `an old workspace location` and `docs/policy/execution.md`, a layout that no longer exists in this workspace. See the [workspace guide](../WORKSPACE.md) for the current layout. Treat them as pattern examples, not as runnable scripts.
