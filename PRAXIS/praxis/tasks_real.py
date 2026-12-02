"""A curated suite of REAL, named, executable coding tasks.

Unlike praxis.tasks (synthetic compositions of random concept chains), these
tasks are hand-written specifications with human names.  Each task is a unary
function over the PRAXIS data types (Int, Bool, Str, List[Int], List[Bool],
List[Str]) with eight visible examples and four hidden examples.

The reference implementation is stored as *source text* (reference_src) and
executed only to derive the exact expected outputs for the curated inputs; it
is never part of a synthesized solution.  Tasks are fully deterministic: the
inputs are curated edge-case sets, the seed is recorded for provenance, and
module import always produces the same examples/holdout.

The suite covers every task family in PRAXIS:

* iint   -- Int -> Int / Bool
* str    -- Str -> Str / Int / Bool
* slist  -- List[Str] -> List[Str] / Int
* ilist  -- List[Int] -> List[Int]
* iagg   -- List[Int] -> Int
* ipred  -- List[Int] -> Bool
* List[Bool] tasks

Every task is verified solvable by praxis.search.synthesize with
max_cost=7 and a 3 second budget (see all_solvable).  The suite deliberately
stays inside the low-cost tier: exhaustive tier-5+ enumeration over list
types does not finish inside a 3 s budget on a laptop, so superficially
attractive names such as 'squares_of_evens' (which need map over filter,
cost 5) are intentionally absent.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .search import Problem, synthesize
from .types import BOOL, INT, LIST_BOOL, LIST_INT, LIST_STR, STR, Type

__all__ = [
    "RealTask",
    "REAL_TASKS",
    "get_task",
    "task_problem",
    "all_solvable",
    "DEFAULT_MAX_COST",
    "DEFAULT_BUDGET",
]

Value = Any

DEFAULT_MAX_COST = 7
DEFAULT_BUDGET = 3.0


@dataclass(frozen=True)
class RealTask:
    """One curated real coding task.

    Attributes
    ----------
    tid:
        Stable identifier, e.g. 'real-double_every'.
    name:
        Human-readable task name, e.g. 'double_every'.
    input_type / output_type:
        The PRAXIS types of the unary function to synthesize.
    examples:
        Eight visible (input, output) pairs shown to the synthesizer.
    holdout:
        Four hidden (input, output) pairs used only for grading.
    description:
        One-line natural-language specification.
    reference_src:
        Python source of the reference function used to derive outputs.
    seed:
        Deterministic curation seed (provenance; construction is fixed).
    """

    tid: str
    name: str
    input_type: Type
    output_type: Type
    examples: tuple[tuple[Value, Value], ...]
    holdout: tuple[tuple[Value, Value], ...]
    description: str
    reference_src: str
    seed: int = 0


@dataclass(frozen=True)
class _Spec:
    """Internal declarative task definition, before outputs are computed."""

    name: str
    input_type: Type
    output_type: Type
    reference_src: str
    visible: tuple[Value, ...]
    hidden: tuple[Value, ...]
    description: str
    seed: int


# ------------------------------------------------------------- construction
def _reference_function(spec: _Spec) -> Callable[[Value], Value]:
    """Compile reference_src and return its single top-level function."""
    namespace: dict[str, Any] = {}
    try:
        exec(compile(spec.reference_src, f"<reference:{spec.name}>", "exec"),
             namespace)
    except SyntaxError as exc:  # pragma: no cover - authoring error
        raise ValueError(f"{spec.name}: invalid reference_src: {exc}") from exc
    definitions = [key for key, value in namespace.items()
                   if callable(value) and not key.startswith("__")]
    if len(definitions) != 1:
        raise ValueError(
            f"{spec.name}: reference_src must define exactly one function, "
            f"found {definitions!r}")
    return namespace[definitions[0]]


def _evaluate(spec: _Spec, reference: Callable[[Value], Value],
              value: Value) -> Value:
    try:
        return reference(value)
    except Exception as exc:  # pragma: no cover - authoring error
        raise ValueError(
            f"{spec.name}: reference raised on input {value!r}: {exc}") from exc


def _check_output(spec: _Spec, output: Value) -> None:
    """Reject degenerate outputs (huge numbers/lists/strings)."""
    if isinstance(output, bool):
        return
    if isinstance(output, int) and abs(output) > 1_000_000:
        raise ValueError(f"{spec.name}: output integer too large: {output}")
    if isinstance(output, str) and len(output) > 200:
        raise ValueError(f"{spec.name}: output string too long: {output!r}")
    if isinstance(output, list) and len(output) > 50:
        raise ValueError(f"{spec.name}: output list too long: {output}")


def _build_task(spec: _Spec) -> RealTask:
    """Materialise one curated spec into a RealTask (deterministic)."""
    reference = _reference_function(spec)
    if len(spec.visible) != 8:
        raise ValueError(f"{spec.name}: expected 8 visible inputs, "
                         f"got {len(spec.visible)}")
    if len(spec.hidden) != 4:
        raise ValueError(f"{spec.name}: expected 4 hidden inputs, "
                         f"got {len(spec.hidden)}")
    inputs = tuple(spec.visible) + tuple(spec.hidden)
    keys = [repr(x) for x in inputs]
    if len(set(keys)) != len(keys):
        raise ValueError(f"{spec.name}: duplicate curated inputs")

    examples: list[tuple[Value, Value]] = []
    holdout: list[tuple[Value, Value]] = []
    for position, value in enumerate(inputs):
        output = _evaluate(spec, reference, value)
        _check_output(spec, output)
        pair = (value, output)
        if position < len(spec.visible):
            examples.append(pair)
        else:
            holdout.append(pair)

    if spec.output_type is BOOL:
        produced = {output for _, output in examples}
        if produced != {True, False}:
            raise ValueError(
                f"{spec.name}: visible examples must cover True and False, "
                f"got {produced!r}")
    else:
        distinct = {repr(output) for _, output in examples}
        if len(distinct) < 3:
            raise ValueError(
                f"{spec.name}: visible examples need >= 3 distinct outputs, "
                f"got {len(distinct)}")

    return RealTask(
        tid=f"real-{spec.name}",
        name=spec.name,
        input_type=spec.input_type,
        output_type=spec.output_type,
        examples=tuple(examples),
        holdout=tuple(holdout),
        description=spec.description,
        reference_src=spec.reference_src,
        seed=spec.seed,
    )


# ------------------------------------------------------------------- specs
_SPECS: tuple[_Spec, ...] = (
    # ---------------------------------------------------------- Int -> Bool
    _Spec(
        name="is_positive",
        input_type=INT,
        output_type=BOOL,
        reference_src="def is_positive(x):\n    return x > 0\n",
        visible=(-5, 0, 3, -1, 7, 12, -9, 1),
        hidden=(-3, 4, 25, -2),
        description="True exactly when the integer is strictly positive.",
        seed=101,
    ),
    # ----------------------------------------------------------- Int -> Int
    _Spec(
        name="zero_clamp",
        input_type=INT,
        output_type=INT,
        reference_src="def zero_clamp(x):\n    return max(x, 0)\n",
        visible=(-7, 0, 5, -1, 2, -12, 9, 1),
        hidden=(-3, 6, -20, 4),
        description="Clamp negative integers up to zero.",
        seed=102,
    ),
    _Spec(
        name="double_plus_one",
        input_type=INT,
        output_type=INT,
        reference_src="def double_plus_one(x):\n    return 2 * x + 1\n",
        visible=(0, 1, -2, 5, -1, 3, 2, -4),
        hidden=(4, -3, 10, -5),
        description="Return twice the input plus one.",
        seed=103,
    ),
    # ------------------------------------------------- Str -> Str / Int / Bool
    _Spec(
        name="shout",
        input_type=STR,
        output_type=STR,
        reference_src='def shout(s):\n    return s.upper() + "!"\n',
        visible=("hi", "abc", "", "a", "z", "hello", "ab", "k"),
        hidden=("praxis", "x", "zz", "q"),
        description="Uppercase the string and append an exclamation mark.",
        seed=111,
    ),
    _Spec(
        name="length_of_reversed",
        input_type=STR,
        output_type=INT,
        reference_src="def length_of_reversed(s):\n    return len(s[::-1])\n",
        visible=("", "a", "abc", "hello", "ab", "xxxxxxx", "zz", "qwerty"),
        hidden=("abcde", "xy", "abcdefgh", "qwertyui"),
        description="Length of the reversed string (equals the original length).",
        seed=112,
    ),
    _Spec(
        name="is_palindrome",
        input_type=STR,
        output_type=BOOL,
        reference_src="def is_palindrome(s):\n    return s == s[::-1]\n",
        visible=("aba", "ab", "", "a", "abc", "abba", "abca", "xyz"),
        hidden=("abcba", "aa", "abcd", "madam"),
        description="True iff the string reads the same backwards.",
        seed=113,
    ),
    # --------------------------------------- List[Str] -> List[Str] / Int
    _Spec(
        name="reverse_words",
        input_type=LIST_STR,
        output_type=LIST_STR,
        reference_src=("def reverse_words(ws):\n"
                       "    return [w[::-1] for w in ws]\n"),
        visible=(["ab", "cd"], ["a"], [], ["abc", "x", "yz"],
                 ["hi", "there"], ["z"], ["pq", "rst"], ["hello"]),
        hidden=(["abc"], ["no", "on"], ["x"], ["xyz", "w"]),
        description="Reverse every word in the list, preserving list order.",
        seed=121,
    ),
    _Spec(
        name="sum_string_lengths",
        input_type=LIST_STR,
        output_type=INT,
        reference_src=("def sum_string_lengths(ws):\n"
                       "    return sum(len(w) for w in ws)\n"),
        visible=([], ["a"], ["ab", "c"], ["hello", "hi"], ["x", "y", "z"],
                 [""], ["abc", "de"], ["aaaa"]),
        hidden=(["ab", "cd", "ef"], ["q"], ["aaaaa"], ["a", "bb", "ccc"]),
        description="Sum the lengths of all strings in the list.",
        seed=122,
    ),
    _Spec(
        name="max_word_length",
        input_type=LIST_STR,
        output_type=INT,
        reference_src=("def max_word_length(ws):\n"
                       "    return max(len(w) for w in ws)\n"),
        visible=(["ab", "cde"], ["a"], ["hello", "hi"], ["ab", "cd"],
                 ["q", "wert"], ["aaa", "bb"], ["x", "yz"], ["abcd"]),
        hidden=(["abc", "defg"], ["z"], ["hello", "world"], ["ab", "c"]),
        description="Length of the longest string in a non-empty list.",
        seed=123,
    ),
    # ----------------------------------------- List[Int] -> List[Int]
    _Spec(
        name="double_every",
        input_type=LIST_INT,
        output_type=LIST_INT,
        reference_src="def double_every(xs):\n    return [2 * x for x in xs]\n",
        visible=([], [1, 2, 3], [-1, 0, 5], [7], [2, 2], [-3], [10, -10], [0]),
        hidden=([4, -2], [5, 5], [9], [-1, 1]),
        description="Double every integer in the list.",
        seed=131,
    ),
    _Spec(
        name="evens_only",
        input_type=LIST_INT,
        output_type=LIST_INT,
        reference_src=("def evens_only(xs):\n"
                       "    return [x for x in xs if x % 2 == 0]\n"),
        visible=([], [1, 2, 3, 4], [2, 4, 6], [1, 3, 5], [-2, 3, -4], [0],
                 [7, 8], [10, -3]),
        hidden=([2, 5, 8], [3, 4], [1], [-2, -4]),
        description="Keep only the even integers, preserving order.",
        seed=132,
    ),
    _Spec(
        name="reverse_sorted",
        input_type=LIST_INT,
        output_type=LIST_INT,
        reference_src=("def reverse_sorted(xs):\n"
                       "    return sorted(xs)[::-1]\n"),
        visible=([], [1, 2, 3], [3, 1, 2], [5], [-1, 3, -2], [2, 2, 1],
                 [0, -5], [4, 4]),
        hidden=([1, 2], [5, 0], [9, 7, 8], [-3]),
        description="Sort the list in descending order.",
        seed=133,
    ),
    # ------------------------------------------------ List[Int] -> Int
    _Spec(
        name="sum_of_squares",
        input_type=LIST_INT,
        output_type=INT,
        reference_src=("def sum_of_squares(xs):\n"
                       "    return sum(x * x for x in xs)\n"),
        visible=([], [1, 2, 3], [-1, 2], [3], [0], [-2, -3], [4, 0], [1, 1, 1]),
        hidden=([2, 3], [1, 2], [-1], [5]),
        description="Sum of the squares of the integers.",
        seed=141,
    ),
    _Spec(
        name="count_positives",
        input_type=LIST_INT,
        output_type=INT,
        reference_src=("def count_positives(xs):\n"
                       "    return sum(1 for x in xs if x > 0)\n"),
        visible=([], [1, 2, 3], [-1, 2, 0], [0], [-1, -2], [5, 6, 7],
                 [0, 0], [1, -1, 2]),
        hidden=([0, 4], [3], [-2, -3, 4, 5], [1, 2, 0, 3]),
        description="Count how many integers are strictly greater than zero.",
        seed=142,
    ),
    _Spec(
        name="min_abs",
        input_type=LIST_INT,
        output_type=INT,
        reference_src=("def min_abs(xs):\n"
                       "    return min(abs(x) for x in xs)\n"),
        visible=([3, -5, 2], [-1], [4, 4], [-7, 2], [0, 3], [-2, -9], [5],
                 [1, -1]),
        hidden=([-3, 8], [-6, -2], [9], [2, -4]),
        description="Smallest absolute value in a non-empty list.",
        seed=143,
    ),
    # ------------------------------------------------ List[Int] -> Bool
    _Spec(
        name="all_even",
        input_type=LIST_INT,
        output_type=BOOL,
        reference_src=("def all_even(xs):\n"
                       "    return all(x % 2 == 0 for x in xs)\n"),
        visible=([2, 4], [1, 2], [], [0], [3], [2, 6, 8], [2, 4, 5], [-2, -4]),
        hidden=([6, 10], [7], [2, 3], [-3, 2]),
        description="True iff every integer in the list is even.",
        seed=151,
    ),
    _Spec(
        name="any_negative",
        input_type=LIST_INT,
        output_type=BOOL,
        reference_src=("def any_negative(xs):\n"
                       "    return any(x < 0 for x in xs)\n"),
        visible=([1, 2], [-1, 2], [], [0], [-5], [3, -4], [2, 7], [0, -1]),
        hidden=([-2, 3], [1, 2, 3], [4], [6]),
        description="True iff the list contains at least one negative integer.",
        seed=152,
    ),
    # ------------------------------------------------ List[Bool] tasks
    _Spec(
        name="any_true",
        input_type=LIST_BOOL,
        output_type=BOOL,
        reference_src="def any_true(bs):\n    return any(bs)\n",
        visible=([True, False], [False], [], [False, False], [True],
                 [True, True], [False, True, False], [False, False, False]),
        hidden=([True, True, True], [True, False, False], [False, True],
                [False, False, False, False]),
        description="True iff at least one boolean in the list is True.",
        seed=161,
    ),
    _Spec(
        name="count_true",
        input_type=LIST_BOOL,
        output_type=INT,
        reference_src=("def count_true(bs):\n"
                       "    return sum(1 for b in bs if b)\n"),
        visible=([True, False], [False], [], [True, True], [False, False],
                 [True], [False, True, False], [True, True, True]),
        hidden=([True, True, False], [False, True, True, False], [False, True],
                [True, True, True, True]),
        description="Count the True values in the list.",
        seed=162,
    ),
)


def _build_all() -> tuple[RealTask, ...]:
    tasks = tuple(_build_task(spec) for spec in _SPECS)
    tids = [task.tid for task in tasks]
    if len(set(tids)) != len(tids):
        raise ValueError("duplicate RealTask tids")
    return tasks


#: The curated suite (deterministic, built at import time).
REAL_TASKS: tuple[RealTask, ...] = _build_all()

_BY_TID: dict[str, RealTask] = {task.tid: task for task in REAL_TASKS}


# ------------------------------------------------------------------- API
def get_task(tid: str) -> RealTask | None:
    """Look up a curated task by tid (e.g. 'real-double_every')."""
    return _BY_TID.get(tid)


def task_problem(rt: RealTask) -> Problem:
    """Build the synthesis Problem for a curated task."""
    return Problem(
        name=rt.tid,
        input_type=rt.input_type,
        output_type=rt.output_type,
        examples=rt.examples,
        holdout=rt.holdout,
        family="real",
        depth=1,
        meta={
            "name": rt.name,
            "description": rt.description,
            "seed": rt.seed,
        },
    )


def all_solvable(max_cost: int = DEFAULT_MAX_COST,
                 budget: float = DEFAULT_BUDGET) -> dict[str, bool]:
    """Self-check: synthesize every curated task; tid -> solved?

    Uses praxis.search.synthesize with the given cost cap and per-task time
    budget.  The default (cost 7, 3 s) is what tests/test_codegen.py asserts.
    """
    results: dict[str, bool] = {}
    for task in REAL_TASKS:
        solution = synthesize(
            task_problem(task),
            max_cost=max_cost,
            time_budget=budget,
        )
        results[task.tid] = solution is not None
    return results
