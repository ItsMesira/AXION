# Project Builder Protocol (`seed/build/`) — §5 Actor Contract

## Explicit Actor Boundary
`seed/build/` is a **deterministic pipeline plus authored templates**. Per §5:
1. Code templates (`detbench/core.py`, `detbench/cli.py`, `tests/test_spec_detbench.py`) carry `produced_by: template`.
2. The trained `AutotelicModel` acts strictly through a fixed JSON protocol in `plan.json` (`produced_by: model`):
   - **Input JSON:** `{"tasks": ["write_core", "write_cli", "write_spec_tests"], "tests": ["test_budget_guard", "test_ci_determinism", "test_cli_roundtrip"]}`
   - **Output JSON:** `{"ordered_tasks": [...], "test_execution_order": [...], "produced_by": "model"}`
3. G3 makes **no** claim that the small CPU model writes free-form source code; it verifies that the end-to-end pipeline turns the frozen B4 request into a clean-checkout tested artifact passing both its own spec tests and the unseen `harness/external_tests/test_b4_external.py`.
