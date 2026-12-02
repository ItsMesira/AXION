# Release process

PRAXIS releases are versioned, packaged, and verified locally. There is no CI:
the gates below are the gate.

## 1. Decide the version

Follow semantic versioning for the project's own milestones. The version is
stored in exactly two places and they must match:

- `VERSION`
- `praxis/__init__.py` → `__version__`

`python -m praxis.cli release-check` fails if they disagree.

## 2. Update the release docs

- `CHANGELOG.md` — add `## [x.y.z] — YYYY-MM-DD — "name"` with Added /
  Changed / Fixed sections.
- `RELEASE_NOTES.md` — title, "New in x.y.z" section, highlights.
- `README.md` — version line, new commands, limitations, progress bar.
- `pyproject.toml` — `project.version`.
- Regenerate evidence if the experiments changed:
  `experiments.report`, `experiments.report_transfer`,
  `experiments.build_site`.

## 3. Run the gates

```bash
cd PRAXIS && . .venv/bin/activate
python -m pytest tests/ -q
python -m praxis.cli release-check
python scripts/demo_artifact.py --out runs/demo_artifact
```

`release-check` verifies version consistency, required docs, and reruns the
test suite. The demo artifact must print PASS for all four steps.

## 4. Build the artifact

```bash
python scripts/make_release.py
cat dist/PRAXIS-<version>.sha256
```

This writes `dist/PRAXIS-<version>.tar.gz` (source, docs, tests, scripts —
no venv, runs or caches) and its SHA-256. Verify the archive lists the expected
top-level directory and that the checksum matches the file.

## 5. Verify the archive

```bash
tar tzf dist/PRAXIS-<version>.tar.gz | head
shasum -a 256 dist/PRAXIS-<version>.tar.gz   # must equal the .sha256
```

## 6. Commit

Commit the version bump, docs, regenerated figures/reports and the new
`dist/` artifacts together, e.g.:

```
release: PRAXIS x.y.z "name"

- <one line per user-visible change>
- gates: pytest tests/, release-check, demo artifact
- artifact: dist/PRAXIS-x.y.z.tar.gz (sha256 ...)
```

Do not rewrite archived results, figures, tags or earlier tarballs.

## Checklist

- [ ] VERSION == __init__.__version__ == pyproject version
- [ ] CHANGELOG and RELEASE_NOTES updated
- [ ] README evidence/progress updated
- [ ] figures/reports/dashboard regenerated from committed run JSON
- [ ] `pytest tests/` green
- [ ] `praxis release-check` green
- [ ] demo artifact PASS
- [ ] dist tarball + sha256 built and verified
- [ ] commit includes `dist/` artifacts
