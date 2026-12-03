# DSL extension for real-code repair — scoping note

Status: experimental, not enabled by default. Written 2026-12-03 after the
2.1.0 release; nothing here changes the shipped 2.1.0 evidence.

## Why

The v2.1 real-code benchmark repairs **0/6 testable** standard-library
functions (7 targets; `docs/REAL_REPAIR.md`). The measured diagnosis in that report is a vocabulary
gap: the targets need string split/join, case folding, prefix tests and
replacement, none of which exist in the language.

## What was added (opt-in)

`praxis/strprims.py` defines seven primitives. Importing the module has no
side effects; `string_prims_enabled()` registers them for a block and restores
the registry afterwards.

| primitive | type | semantics |
|---|---|---|
| `split_ws` | Str -> List[Str] | `str.split()` (empty string -> `[]`) |
| `join_sp` | List[Str] -> Str | `" ".join(xs)` |
| `capwords` | Str -> Str | `string.capwords` |
| `strip` | Str -> Str | `str.strip()` |
| `starts_with` | Str, Str -> Bool | `str.startswith` |
| `ends_with` | Str, Str -> Bool | `str.endswith` |
| `replace` | Str, Str, Str -> Str | `str.replace` |

They are total on well-typed inputs. Tests: `tests/test_strprims.py`
(8 tests; semantics, synthesis integration for word count / capwords /
replace, and registry restoration). Synthesis does use them: a word-count
problem is solved as `len_LStr(split_ws(s))` at cost 2 and a capwords problem
as the `capwords` primitive at cost 1.

## The measured result: the primitives alone do not move the benchmark

Repair benchmark with the primitives registered but the pipeline unchanged:
`0/7` targets (`0/6` testable; unchanged). Two blockers dominated:

1. **Repair was unary-only.** `praxis/repair.py::_unary_parameter` rejected any
   function with more than one positional parameter, so `string.capwords(s,
   sep=None)` and `shlex.split(s, comments=False, posix=True)` were excluded
   before synthesis. Fixed 2026-12-03: optional trailing parameters with
   defaults are now accepted (the example extractor only builds one-argument
   calls); `tests/test_repair.py` covers it. With both changes the explicit
   `--with-strprims` run repairs `string.capwords` and reports **1/7**
   targets (1/6 testable); the default run stays 0/7 so the published
   measurement remains comparable.
2. **The literal pool is four symbols.** `prims.STR_CONSTANTS = ("", "a", "!",
   "z")`. `glob.escape` needs `"["`, `"*"`, `"?"`; `shlex.quote` needs
   `"'"` and `"\\"`; `fnmatch.translate` needs regex punctuation. Search
   cannot write a program containing a literal the language cannot spell.

So the 0/7 is not fixed by adding operations alone. A repair DSL needs a
symbol pool that contains the punctuation these functions manipulate; the
optional-argument part of the pipeline is now fixed.

A third, smaller trap: a primitive's `src` template is spliced into Python
source. `capwords({0})` would resolve to the target function itself after
splicing, so `capwords` renders as an inline generator expression instead
(`' '.join(w.capitalize() for w in (s).split())`). Any primitive whose name
could collide with a spliced function must render inline.

## Search-space cost (why this stays opt-in)

The synthesizer enumerates per cost tier over `PRIMS`; adding seven primitives
adds combinations at every tier and changes the order and identity of the
programs the search returns. The 2.1.0 headline (0.933 [0.917, 0.956], 106
tests, tag `v2.1.0`) was measured without them. Enabling them by default is a
versioned event:

- bump to 2.2.0 (minor: new vocabulary, same semantics);
- re-run the five-seed matrix (`python -m experiments.run_matrix`,
  `reproduce.sh`, ~1.5 h) and the transfer/mutation reports;
- regenerate `docs/results`, the dashboard and the release artifact;
- add a prereg only if the change is claimed to affect a hypothesis (it is a
  capability extension, not a study).

Until then, 2.1.0 remains reproducible on its tag: `git switch v2.1.0`.

## Recommended next increments

1. **Symbol pool, measured separately.** Add a typed punctuation pool
   (`" "`, `"'"`, `"\\"`, `"["`, `"]"`, `"*"`, `"?"`, `"-"`) and measure the
   candidate blow-up per tier before enabling. This is the change most likely
   to move `glob.escape` / `shlex.quote`; it is also the riskiest because it
   multiplies every tier's constants.
2. **Optional-argument unary support in repair.** Done 2026-12-03 (see
   above); it is a prerequisite for capwords-like targets, not a result on
   its own.
3. **Enable the primitives in the benchmark explicitly.** A
   `--with-strprims` flag on `experiments.repo_mutation_bench` keeps the
   default 0/7 measurement comparable and reports the enabled number
   separately.
4. **Then re-measure.** Mutation benchmark first (cheap, 20 s), headline
   matrix only if the mutation result justifies a release.

## Non-goals

- No regex engine, no general quoting/escaping semantics: `fnmatch.translate`
  is out of scope for this vocabulary.
- No change to the type system; all primitives are monomorphic over the
  existing universe.
- No silent change to the 2.1.0 release artifacts or results.
