#!/usr/bin/env python3
"""Equal-information guidance probe (2x2: arms U / A / B).

Implements review-probe/PREREG-2X2-PROBE.md exactly. Stdlib only.
Frozen before execution; the only permitted pre-evaluation tuning is the
single dev-pass budget selection described in the pre-registration.
"""

import hashlib
import heapq
import json
import os
import random
import sys
import time

# ---------------------------------------------------------------- frozen config
LIST_OPS = ("sort", "rev", "dedup", "swap")
RED_OPS = ("sum", "max", "min", "len", "first", "last", "count_even")
INT_OPS = ("add1", "mul2", "neg")

MAX_CHAIN = 4
MAX_ICHAIN = 2
N_EXAMPLES = 6
LIST_LEN = 4
VAL_MAX = 10

W_UNIFORM = (0.0, 0.0, 0.0, 0.0, 0.0, 1.0)
W_HAND = (100.0, 5.0, 8.0, 2.0, 5.0, 1.0)  # frozen before any run

TRAIN_SEED0 = 41001
TRAIN_N = 40
TRAIN_BUDGET = 4000
DEV_SEEDS = (41001, 41002, 41003, 41004, 41005)
EVAL_SEEDS = (42001, 42002, 42003)
EVAL_N = 24
RIDGE_LAMBDA = 1.0
WALL_CAP_S = 900

T0 = time.time()


# ---------------------------------------------------------------- semantics
def apply_list(op, x):
    if op == "sort":
        return tuple(sorted(x))
    if op == "rev":
        return tuple(reversed(x))
    if op == "dedup":
        return tuple(sorted(set(x)))
    # swap: first/last exchanged
    return (x[-1],) + tuple(x[1:-1]) + (x[0],)


def apply_red(op, x):
    if op == "sum":
        return sum(x)
    if op == "max":
        return max(x)
    if op == "min":
        return min(x)
    if op == "len":
        return len(x)
    if op == "first":
        return x[0]
    if op == "last":
        return x[-1]
    return sum(1 for v in x if v % 2 == 0)


def apply_int(op, v):
    if op == "add1":
        return v + 1
    if op == "mul2":
        return v * 2
    return -v


# node = (kind, chain, red, ichain); kind in {"list","int"}
def eval_node(node, x):
    kind, chain, red, ichain = node
    cur = x
    for op in chain:
        cur = apply_list(op, cur)
    if kind == "list":
        return cur
    v = apply_red(red, cur)
    for op in ichain:
        v = apply_int(op, v)
    return v


def eval_sig(node, xs):
    return tuple(eval_node(node, x) for x in xs)


def node_size(node):
    kind, chain, red, ichain = node
    return len(chain) + (1 if red else 0) + len(ichain)


def children(node):
    kind, chain, red, ichain = node
    out = []
    if kind == "list":
        if len(chain) < MAX_CHAIN:
            for op in LIST_OPS:
                out.append(("list", chain + (op,), None, ()))
        for r in RED_OPS:
            out.append(("int", chain, r, ()))
    else:
        if len(ichain) < MAX_ICHAIN:
            for op in INT_OPS:
                out.append(("int", chain, red, ichain + (op,)))
    return out


# ---------------------------------------------------------------- features
def features(sig, ys, size):
    n = len(sig)
    exact = sum(1 for o, t in zip(sig, ys) if o == t) / n
    tmatch = 1.0 if (isinstance(sig[0], tuple) == isinstance(ys[0], tuple)) else 0.0
    jac, sortag, dist = [], [], []
    for o, t in zip(sig, ys):
        if isinstance(o, tuple) and isinstance(t, tuple):
            so, st = set(o), set(t)
            jac.append(len(so & st) / max(1, len(so | st)))
            sortag.append(1.0 if (list(o) == sorted(o)) == (list(t) == sorted(t)) else 0.0)
            if len(o) == len(t):
                dist.append(sum(abs(a - b) for a, b in zip(o, t)) / (VAL_MAX * len(o)))
            else:
                dist.append(1.0)
        elif isinstance(o, int) and isinstance(t, int):
            jac.append(0.0)
            sortag.append(0.0)
            dist.append(min(1.0, abs(o - t) / VAL_MAX))
        else:
            jac.append(0.0)
            sortag.append(0.0)
            dist.append(1.0)
    return (
        exact,
        tmatch,
        sum(jac) / n,
        sum(sortag) / n,
        1.0 - sum(dist) / n,
        1.0 / (1.0 + size),
    )


def dot(w, f):
    return sum(a * b for a, b in zip(w, f))


# ---------------------------------------------------------------- tasks
def gen_task(rng):
    while True:
        xs = [tuple(rng.randrange(VAL_MAX) for _ in range(LIST_LEN)) for _ in range(N_EXAMPLES)]
        chain = tuple(rng.choice(LIST_OPS) for _ in range(rng.choice([1, 2])))
        red = rng.choice(RED_OPS)
        ichain = tuple(rng.choice(INT_OPS) for _ in range(rng.choice([0, 1])))
        tgt = ("int", chain, red, ichain)
        ys = eval_sig(tgt, xs)
        if len(set(ys)) == 1:  # constant target: trivially solvable, skip
            continue
        # reject if any single-primitive program already matches (keeps size>=2 tasks)
        trivial = [("list", (op,), None, ()) for op in LIST_OPS]
        trivial += [("int", (), r, ()) for r in RED_OPS]
        if any(eval_sig(t, xs) == ys for t in trivial):
            continue
        return xs, ys, tgt


def gen_tasks(seed, count):
    rng = random.Random(seed)
    return [gen_task(rng) for _ in range(count)]


# ---------------------------------------------------------------- search
def search(xs, ys, weights, budget):
    """Best-first over observational signatures. Returns (solved, evals, seen)."""
    start = ("list", (), None, ())
    counter = 0
    heap = [(0.0, counter, start)]
    seen = {}
    evals = 0

    while heap and evals < budget:
        _, _, node = heapq.heappop(heap)
        sig = eval_sig(node, xs)
        key = (node[0], sig)
        if key in seen:
            continue
        seen[key] = node
        evals += 1
        if sig == ys:
            return True, evals, seen
        f = features(sig, ys, node_size(node))
        for ch in children(node):
            csig = eval_sig(ch, xs)
            if (ch[0], csig) in seen:
                continue
            counter += 1
            heapq.heappush(heap, (-dot(weights, f), counter, ch))

    return False, evals, seen


def search_collect(xs, ys, weights, budget):
    """Search that returns labelled rows for training (on-path = 1)."""
    start = ("list", (), None, ())
    counter = 0
    heap = [(0.0, counter, start)]
    seen = {}
    parent = {}
    rowmap = {}
    evals = 0
    win = None

    while heap and evals < budget:
        _, _, node = heapq.heappop(heap)
        sig = eval_sig(node, xs)
        key = (node[0], sig)
        if key in seen:
            continue
        seen[key] = node
        evals += 1
        size = node_size(node)
        f = features(sig, ys, size)
        rowmap[node] = f
        if sig == ys:
            win = node
            break
        for ch in children(node):
            csig = eval_sig(ch, xs)
            ckey = (ch[0], csig)
            if ckey in seen:
                continue
            parent.setdefault(ch, node)
            counter += 1
            heapq.heappush(heap, (-dot(weights, f), counter, ch))

    rows = []
    onpath = set()
    if win is not None:
        cur = win
        while cur is not None:
            onpath.add(cur)
            cur = parent.get(cur)
    for node, f in rowmap.items():
        if not any(True for _ in ()):  # keep structure explicit
            rows.append((f, 1 if node in onpath else 0))
    return (win is not None), evals, rows


# ---------------------------------------------------------------- ridge
def solve_linear(A, b):
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            continue
        M[c], M[p] = M[p], M[c]
        pv = M[c][c]
        for j in range(c, n + 1):
            M[c][j] /= pv
        for r in range(n):
            if r != c and abs(M[r][c]) > 1e-15:
                fac = M[r][c]
                for j in range(c, n + 1):
                    M[r][j] -= fac * M[c][j]
    return [M[i][n] for i in range(n)]


def ridge(rows, lam=RIDGE_LAMBDA):
    d = len(rows[0][0])
    A = [[0.0] * d for _ in range(d)]
    b = [0.0] * d
    for f, y in rows:
        for i in range(d):
            b[i] += f[i] * y
            for j in range(d):
                A[i][j] += f[i] * f[j]
    for i in range(d):
        A[i][i] += lam
    return solve_linear(A, b)


# ---------------------------------------------------------------- stats
def boot_ci(pairs, iters=2000, seed=7):
    rng = random.Random(seed)
    n = len(pairs)
    diffs = []
    for _ in range(iters):
        s = 0
        for _ in range(n):
            s += pairs[rng.randrange(n)]
        diffs.append(s / n)
    diffs.sort()
    return diffs[int(0.025 * iters)], diffs[int(0.975 * iters)]


def dumpsha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ---------------------------------------------------------------- main
def run():
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = os.path.join(here, "output")
    os.makedirs(outdir, exist_ok=True)

    # ---- dev pass: budget selection (frozen rule)
    dev_tasks = []
    for s in DEV_SEEDS:
        dev_tasks.extend(gen_tasks(s, 2))
    dev_union = {}
    for budget in (700, 1200, 2000):
        solved_any = 0
        for (xs, ys, _t) in dev_tasks:
            ok = False
            for w in (W_UNIFORM, W_HAND):
                if search(xs, ys, w, budget)[0]:
                    ok = True
                    break
            solved_any += 1 if ok else 0
        dev_union[budget] = solved_any / len(dev_tasks)
    target = 0.5
    budget = min(dev_union, key=lambda b: abs(dev_union[b] - target))
    dev_note = {str(k): round(v, 4) for k, v in dev_union.items()}
    if not (0.15 <= dev_union[budget] <= 0.85):
        out = {
            "status": "STOPPED_NON_DISCRIMINATING",
            "dev_union_solve_rate": dev_note,
            "selected_budget": budget,
            "note": "no budget landed in [0.15,0.85]; no evaluation run performed",
        }
        path = os.path.join(outdir, "probe-stopped.json")
        with open(path, "w") as fh:
            json.dump(out, fh, indent=2)
        print(json.dumps(out, indent=2))
        return

    # ---- training for arm B (seeds 41001..41040, disjoint from eval)
    train_tasks = []
    for i in range(TRAIN_N):
        train_tasks.extend(gen_tasks(TRAIN_SEED0 + i, 1))
    train_rows = []
    train_evals = 0
    train_solved = 0
    for (xs, ys, _t) in train_tasks:
        ok, ev, rows = search_collect(xs, ys, W_UNIFORM, TRAIN_BUDGET)
        train_evals += ev
        train_solved += 1 if ok else 0
        train_rows.extend(rows)
    w_learned = ridge(train_rows)

    # ---- evaluation
    arms = {"U": W_UNIFORM, "A": W_HAND, "B": tuple(w_learned)}
    results = {k: [] for k in arms}
    evals_used = {k: 0 for k in arms}
    cap_hit = False

    for s in EVAL_SEEDS:
        for (xs, ys, _t) in gen_tasks(s, EVAL_N):
            if time.time() - T0 > WALL_CAP_S:
                cap_hit = True
                break
            for name, w in arms.items():
                ok, ev, _ = search(xs, ys, w, budget)
                results[name].append(1 if ok else 0)
                evals_used[name] += ev
        if cap_hit:
            break

    n = len(results["U"])
    rate = {k: sum(v) / n for k, v in results.items()}
    pairs_BA = [results["B"][i] - results["A"][i] for i in range(n)]
    pairs_BU = [results["B"][i] - results["U"][i] for i in range(n)]
    pairs_AU = [results["A"][i] - results["U"][i] for i in range(n)]

    out = {
        "status": "CAP_HIT" if cap_hit else "COMPLETED",
        "interpreter": sys.version.split()[0],
        "prereg_sha256": dumpsha(os.path.join(here, "PREREG-2X2-PROBE.md")),
        "script_sha256": dumpsha(os.path.abspath(__file__)),
        "dev_union_solve_rate": dev_note,
        "selected_budget": budget,
        "train": {
            "tasks": len(train_tasks),
            "solved_by_uniform": train_solved,
            "evals": train_evals,
            "rows": len(train_rows),
            "positives": sum(y for _f, y in train_rows),
            "w_learned": [round(v, 6) for v in w_learned],
        },
        "eval": {
            "task_instances": n,
            "budget_per_task": budget,
            "solve_rate": {k: round(v, 4) for k, v in rate.items()},
            "evals_used": evals_used,
            "total_evals_all_arms": sum(evals_used.values()),
            "delta_B_minus_A": round(rate["B"] - rate["A"], 4),
            "delta_B_minus_A_ci95": [round(x, 4) for x in boot_ci(pairs_BA)],
            "delta_B_minus_U": round(rate["B"] - rate["U"], 4),
            "delta_B_minus_U_ci95": [round(x, 4) for x in boot_ci(pairs_BU)],
            "delta_A_minus_U": round(rate["A"] - rate["U"], 4),
            "delta_A_minus_U_ci95": [round(x, 4) for x in boot_ci(pairs_AU)],
        },
        "wall_clock_s": round(time.time() - T0, 1),
    }

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    path = os.path.join(outdir, "probe-%s.json" % stamp)
    with open(path, "w") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(out, indent=2))
    print("\nwrote", path)


if __name__ == "__main__":
    run()
