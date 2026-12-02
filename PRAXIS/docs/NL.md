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

## Limits

- The grammar is finite and hand-written; unknown phrasings are rejected
  rather than guessed.
- Typical cost ≤ 7 means phrases must compose a handful of builtin primitives;
  e.g. "sum of the even numbers" needs a filter inside an aggregate and is
  currently outside the default budget, so it is not advertised.
- Examples are generated from the reference implementation; the synthesizer
  never sees the reference source, only the examples.
- Output types are Int, Bool, Str and List[Int]/List[Str]/List[Bool]; floats,
  dicts and tuples are not part of the NL language.
