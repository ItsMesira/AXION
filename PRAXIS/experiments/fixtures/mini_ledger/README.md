# mini_ledger

mini_ledger is a small ledger toolkit used to explore how a Python package is
laid out and tested. It is deliberately tiny: a handful of pure functions split
across three modules, plus a pytest suite that exercises every function.

## Modules

- `mini_ledger/core.py` - scoring, sign checks, list doubling, and simple
  aggregates such as the total and the largest value.
- `mini_ledger/format.py` - text helpers for shouting, quieting, reversing,
  and taking initials.
- `mini_ledger/rules.py` - ledger rules for penalties, integer halves,
  descending sorts, zero checks, and the flat fee.

## Running the tests

From the fixture root:

```bash
python -m pytest -q
```

The suite uses plain table-style assertions, no fixtures, and no plugins.
