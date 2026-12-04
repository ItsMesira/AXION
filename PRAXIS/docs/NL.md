# Natural-language front end

PRAXIS accepts English descriptions of small list/string/integer tasks and
turns them into executable, pytest-verified Python. There is no language model
in this path: a hand-written semantic grammar maps the sentence to a typed
pipeline, a reference implementation is rendered, examples are generated and
executed, and the from-scratch synthesizer must solve the same task from those
examples. A phrase is only advertised in `supported_phrases()` when that whole
loop succeeds — the UI never promises a task the engine cannot solve.

## How a phrase becomes a program

1. **Normalise** — lowercase, strip punctuation, canonicalise plurals and
   filler prefixes ("please …", "write a function that …").
2. **Parse** — regex rules produce a semantic plan: a language (`ilist`,
   `slist`, `blist`, `str`, `int`), an ordered pipeline of operations
   (`map:square`, `filter:even`, `sort`, `take:3`, …), an optional terminal
   (`sum`, `len`, `max`, `count`, `all`, `any`, `palindrome`, …) and an
   optional element predicate.
3. **Render and execute a reference** — the plan is rendered as readable Python
   and run on sampled inputs to produce 8 visible examples and 4 holdout pairs.
4. **Synthesize and verify** — praxis.search must find a program with cost ≤ 7
   that fits the visible examples and the holdout. Only then is the phrase
   supported.
5. **Ask** — `praxis ask "..."` prints the synthesized Python and writes a
   `.py` file, verified with pytest.

## Vocabulary (85 verified phrases, v1.3)

The catalog covers, among others:

| kind | examples |
|---|---|
| List[Int] maps | `double every element`, `triple every element`, `square every element`, `negate all numbers`, `add one to each element`, `increment every element`, `decrement every element`, `absolute value of every number` |
| List[Int] filters | `only even numbers`, `keep the positives`, `remove the negatives`, `drop the negative numbers`, `keep only the positive numbers`, `remove the odd numbers`, `keep the numbers above 5`, `only even` |
| List[Int] reorder / slice | `sort the numbers`, `sort and reverse`, `reverse the list`, `first 3`, `drop the first 2`, `last 3 numbers`, `last 2 elements`, `keep the last 2` |
| List[Int] aggregates | `sum of the numbers`, `total of the numbers`, `add up the numbers`, `sum of squares`, `sum of the positive numbers`, `sum of the negative numbers`, `largest number`, `smallest number`, `minimum number`, `maximum number`, `count the positives`, `count the numbers`, `count the odd numbers` |
| List[Int] predicates | `are all numbers even`, `are all numbers positive`, `are any numbers positive`, `is any number negative`, `is every number negative` |
| List[Str] | `reverse every word`, `uppercase every word`, `lowercase every word`, `sort the words`, `reverse the word list`, `sum of word lengths`, `longest word length`, `shortest word length` |
| Str | `uppercase`, `lowercase`, `reverse the text`, `reverse the string`, `length of the text`, `is a palindrome`, `is the text empty`, `length of the reversed text` |
| Int | `double the number`, `triple the number`, `increment the number`, `decrement the number`, `negate the number`, `square the number`, `absolute value of the number`, `clamp at zero`, `double plus one`, `is the number even`, `is the number odd`, `is the number positive`, `is the number negative`, `is it zero` |
| List[Bool] | `count the trues`, `count the false values`, `are all true`, `are all false`, `is any true` |

Variants are accepted: `keep`/`only`/`filter`, `every`/`each`/`all`, optional
articles and nouns, several phrasings per pattern. `supported_phrases()`
returns the canonical advertised list; `parse()` accepts the grammar's other
variants too as long as the engine solves them.

## Adding a phrase

1. Add a regex rule to `_base_table()` (or an aggregate/predicate list) that
   builds a `_Plan` using operations the renderer already supports.
2. Add the operation to `_MAP_EXPR` / `_INT_EXPR` / `pred_expr` if it is new.
3. Run `python -m praxis.cli ask "<phrase>"`. If the synthesizer cannot solve
   it, do not advertise it. `nl.parse()` returns None for unsupported text.
4. Add the phrase to `_SUPPORTED_PHRASES` and run `pytest tests/test_nl.py`;
   the test suite parses every advertised phrase and requires a real program.

## Learning paraphrases and programs (local language memory)

The grammar is fixed, but the front end can learn vocabulary and new
behaviour from demonstrations.  The memory is a separate, opt-in layer
(`praxis.paraphrase.LanguageMemory`); `praxis.nl.parse` never reads it, so
code that wants the pure grammar keeps deterministic behaviour.

Teach a phrasing by pairing it with one the grammar already supports:

```bash
python -m praxis.cli teach "flip the list" --as "reverse the list"
python -m praxis.cli ask "flip the numbers"
```

The demonstration form needs no canonical phrase; examples select the plan:

```bash
python -m praxis.cli teach "flip the list" \
  --example "[1, 2, 3, 4]" "[4, 3, 2, 1]" \
  --example "[2, 1, 3]" "[3, 1, 2]" \
  --example "[]" "[]"
```

Every supported plan of the inferred input type is executed against the
examples.  If exactly one plan fits, the exact phrase is stored as an alias to
that plan's canonical phrase, and safe substitutions are derived when the
alignment allows, so the meaning generalizes to new slots.

If no plan fits and at least six examples are given, the open-ended path runs:
the synthesizer searches for a new program, two examples (four for larger
sets) are held out to check generalization, and the phrase is bound to the
resulting term.  For example:

```bash
python -m praxis.cli teach "add two to every number" \
  --example "[1, 2, 3]" "[3, 4, 5]" \
  --example "[0]" "[2]" \
  --example "[-1, 1]" "[1, 3]" \
  --example "[5, 5]" "[7, 7]" \
  --example "[2]" "[4]" \
  --example "[10]" "[12]"
```

The term is stored with its types and replayed exactly; `praxis ask` then
writes and pytest-verifies it.  Ambiguous examples (several plans fit) and
behaviours the synthesizer cannot produce are rejected rather than guessed.

In the `--as` form, the correction is normalised and aligned token by token.
Only *unknown*
source words become rewrite rules (`flip -> reverse`); words the grammar
already knows cannot be redefined, and articles may be swapped freely
(`a`/`the`).  The induced rewrite must parse, and the rewritten task must be
solved by `praxis.search` on its visible and holdout examples, before the
rule is stored.  Rules live in `runs/language_memory.json` (git-ignored) and
are consulted only when the built-in grammar fails.

One correction generalises across slots and input types: after
`flip the list -> reverse the list`, both `flip the numbers` (List[Int]) and
`flip the text` (Str) parse and solve.  Re-teaching the same pair increments
the rule's count and keeps up to three examples.  The `ask` command and the
TUI/Studio ask screens consult this memory when it exists.

Reproduce the generalisation measurement with
`python scripts/paraphrase_demo.py`: the built-in grammar solves 0/8 held-out
phrasings, and three corrections taught purely by demonstration take it to 8/8.

A learned rule is context-free, so it can overgeneralise.  Verification
proves that the rewritten task is solvable, not that it matches an unstated
intent.  Corrections that add or drop non-filler words, or that reorder the
sentence, are rejected on purpose.

## Limits

- The grammar is finite and hand-written; unknown phrasings are rejected
  rather than guessed (unless the local paraphrase memory was taught them).
- Typical cost ≤ 7 means phrases must compose a handful of builtin primitives;
  e.g. "sum of squares of even numbers" parses but is not solved at the
  default budget, so it is not advertised.
- The 85-phrase catalogue is static; learned paraphrases are not added to
  `supported_phrases()`, so the advertised vocabulary stays auditable.
- A demonstration can synthesize a new program when no known plan fits
  (at least six examples; part of them held out).  Such phrases are replayed
  exactly and do not yet generalize to new slots, unlike alias rules.
  Ambiguous example sets are rejected rather than guessed.
- Examples are generated from the reference implementation; the synthesizer
  never sees the reference source, only the examples.
- Output types are Int, Bool, Str and List[Int]/List[Str]/List[Bool]; floats,
  dicts and tuples are not part of the NL language.
