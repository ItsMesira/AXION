# DEVIATIONS — materialization notes

Recorded by the local runner that materialized the Mode C brief. Append-only.

1. **Location.** The brief's quick-start path is `seed-axion/axion-seed-001/`. This tree lives at
   `/Users/blue/Projects/AXION/AXION-SEED/` (the folder the user asked to set up). All relative
   paths are unchanged; `run.sh` resolves its own directory.

2. **Parent repository untouched (C9).** The brief permits one edit to the parent
   `/Users/blue/Projects/AXION/.gitignore` (`seed-axion/`). That edit is disabled by default
   because the actual folder is `AXION-SEED/` and the parent repo is outside this task. Set
   `AXION_SEED_EDIT_ROOT_GITIGNORE=1` to enable the delivered behaviour.

3. **torch wheel is opt-in (C8).** The brief installs `torch==2.15.0` into `.venv` before
   `prereg.json`. The executable substrate is pure standard library and never imports torch
   (`seed/run/probe_env.py` only probes it). The default path therefore creates the venv and
   skips the network install; `env.json` reports `torch: not_installed`. Set
   `AXION_SEED_INSTALL_TORCH=1` to attempt the delivered install.

4. **No `DELIVERY.md` copy of the full brief.** The brief's own markdown contains
   `harness/verify/verifier.py`; keeping a second copy inside the sandbox tree would defeat the
   disappearing-verifier property. The tree is materialized directly and this file records the
   provenance instead.

5. **Isolation is advisory, as specified.** `sandbox-exec` enforces `(deny network*)` but not
   path-scoped reads on macOS 27.2.1. The verifier is unlinked into parent RAM for every attempt
   and SHA-256 checked on restore; the ledger logs `ISOLATION=advisory-ledger`. The child also
   runs with `PYTHONPATH` pointing at the sandbox root, so `harness/catalog.py` is importable by
   the child. The shipped solver does not exploit this, but the isolation claim is exactly the
   one the brief makes: verifier absent from its path, not OS-level confinement.

6. **Runnability fixes applied after materialization** (see `FINDINGS.md` for the measured
   effect): added `seed/solve/__main__.py` (the brief's `python -m seed.solve` cannot work
   without it); replaced wall-clock `cost_ms` with deterministic `cost_tokens` in the skill
   eviction key; made G2's telemetry read defensive. These are correctness fixes, not gate
   tuning: no threshold, seed, eval set, or arm definition changed.
