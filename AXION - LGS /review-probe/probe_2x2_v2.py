#!/usr/bin/env python3
"""Equal-information guidance probe v2 (arms U / A / B) — larger family.

Implements review-probe/PREREG-2X2-PROBE-V2.md exactly. Stdlib only.
"""

import hashlib
import heapq
import json
import os
import random
import sys
import time

# ---------------------------------------------------------------- frozen config
LIST_OPS = ("sort", "sortd", "rev", "dedup", "rot1", "rot2", "swap")
RED_OPS = ("sum", "max", "min", "len", "first", "last", "count_even", "span", "headlast")
INT_OPS = ("add1", "add2", "add3", "add5", "mul2", "mul3", "neg", "abs")

MAX_CHAIN = 5
MAX_ICHAIN = 3
N_EXAMPLES = 6
LIST_LEN = 5
VAL_MAX = 20

W_UNIFORM = (0.0, 0.0, 0.0, 0.0, 0.0, 1.0)
W_HAND = (100.0, 5.0, 8.0, 2.0, 5.0, 1.0)  # unchanged from v1, frozen

TRAIN_SEED0 = 43001
TRAIN_N = 60
TRAIN_BUDGET = 6000
TRAIN_K = (1, 2)          # shallower training distribution
TRAIN_M = (0, 1)

DEV_SEEDS = (43001, 43002, 43003, 43004, 43005)
DEV_BUDGETS = (1500, 4000, 8000)
EVAL_SEEDS = (44001, 44002, 44003)
EVAL_N = 24
EVAL_K = (1, 2, 3)
EVAL_M = (1, 2)

RIDGE_LAMBDA = 1.0
WALL_CAP_S = 900
T0 = time.time()


# ---------------------------------------------------------------- semantics
def apply_list(op, x):
    if op == "sort":
        return tuple(sorted(x))
    if op == "sortd":
        return tuple(sorted(x, reverse=True))
    if op == "rev":
        return tuple(reversed(x))
    if op == "dedup":
        return tuple(sorted(set(x)))
    if op == "rot1":
        return x[1:] + x[:1]
    if op == "rot2":
        return x[2:] + x[:2]
    return (x[-1],) + tuple(x[1:-1]) + (x[0],)  # swap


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
    if op == "count_even":
        return sum(1 for v in x if v % 2 == 0)
    if op == "span":
        return max(x) - min(x)
    return x[0] + x[-1]  # headlast


def apply_int(op, v):
    if op == "add1":
        return v + 1
    if op == "add2":
        return v + 2
    if op == "add3":
        return v + 3
    if op == "add5":
        return v + 5
    if op == "mul2":
        return v * 2
    if op == "mul3":
        return v * 3
    if op == "neg":
        return -v
    return abs(v)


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
    elif len(ichain) < MAX_ICHAIN:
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
    return (exact, tmatch, sum(jac) / n, sum(sortag) / n,
            1.0 - sum(dist) / n, 1.0 / (1.0 + size))


def dot(w, f):
    return sum(a * b for a, b in zip(w, f))


# ---------------------------------------------------------------- tasks
def gen_task(rng, ks, ms):
    while True:
        xs = [tuple(rng.randrange(VAL_MAX) for _ in range(LIST_LEN)) for _ in range(N_EXAMPLES)]
        chain = tuple(rng.choice(LIST_OPS) for _ in range(rng.choice(ks)))
        red = rng.choice(RED_OPS)
        ichain = tuple(rng.choice(INT_OPS) for _ in range(rng.choice(ms)))
        tgt = ("int", chain, red, ichain)
        ys = eval_sig(tgt, xs)
        if len(set(ys)) == 1:
            continue
        trivial = [("list", (op,), None, ()) for op in LIST_OPS]
        trivial += [("int", (), r, ()) for r in RED_OPS]
        if any(eval_sig(t, xs) == ys for t in trivial):
            continue
        return xs, ys, tgt


def gen_tasks(seed, count, ks, ms):
    rng = random.Random(seed)
    return [gen_task(rng, ks, ms) for _ in range(count)]


# ---------------------------------------------------------------- search
def search(xs, ys, weights, budget):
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
            if (ch[0], eval_sig(ch, xs)) in seen:
                continue
            counter += 1
            heapq.heappush(heap, (-dot(weights, f), counter, ch))
    return False, evals, seen


def search_collect(xs, ys, weights, budget):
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
        rowmap[node] = features(sig, ys, node_size(node))
        if sig == ys:
            win = node
            break
        f = rowmap[node]
        for ch in children(node):
            if (ch[0], eval_sig(ch, xs)) in seen:
                continue
            parent.setdefault(ch, node)
            counter += 1
            heapq.heappush(heap, (-dot(weights, f), counter, ch))
    onpath = set()
    if win is not None:
        cur = win
        while cur is not None:
            onpath.add(cur)
            cur = parent.get(cur)
    rows = [(f, 1 if n in onpath else 0) for n, f in rowmap.items()]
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
    out = []
    for _ in range(iters):
        s = 0
        for _ in range(n):
            s += pairs[rng.randrange(n)]
        out.append(s / n)
    out.sort()
    return out[int(0.025 * iters)], out[int(0.975 * iters)]


def dumpsha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ---------------------------------------------------------------- main
def run():
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = os.path.join(here, "output")
    os.makedirs(outdir, exist_ok=True)

    # dev gate
    dev_tasks = []
    for s in DEV_SEEDS:
        dev_tasks.extend(gen_tasks(s, 2, EVAL_K, EVAL_M))
    dev_union = {}
    for budget in DEV_BUDGETS:
        solved_any = 0
        for (xs, ys, _t) in dev_tasks:
            ok = any(search(xs, ys, w, budget)[0] for w in (W_UNIFORM, W_HAND))
            solved_any += 1 if ok else 0
        dev_union[budget] = solved_any / len(dev_tasks)
    budget = min(dev_union, key=lambda b: abs(dev_union[b] - 0.5))
    dev_note = {str(k): round(v, 4) for k, v in dev_union.items()}
    if not (0.15 <= dev_union[budget] <= 0.85):
        out = {"status": "STOPPED_NON_DISCRIMINATING", "version": 2,
               "dev_union_solve_rate": dev_note, "selected_budget": budget,
               "note": "no budget in [0.15,0.85]; no evaluation run performed",
               "wall_clock_s": round(time.time() - T0, 1)}
        path = os.path.join(outdir, "probe-v2-stopped.json")
        with open(path, "w") as fh:
            json.dump(out, fh, indent=2)
        print(json.dumps(out, indent=2))
        return

    # train arm B on its own solved shallower tasks
    train_tasks = []
    for i in range(TRAIN_N):
        train_tasks.extend(gen_tasks(TRAIN_SEED0 + i, 1, TRAIN_K, TRAIN_M))
    rows = []
    train_evals = 0
    train_solved = 0
    for (xs, ys, _t) in train_tasks:
        ok, ev, r = search_collect(xs, ys, W_UNIFORM, TRAIN_BUDGET)
        train_evals += ev
        train_solved += 1 if ok else 0
        rows.extend(r)
    w_learned = ridge(rows)

    # evaluation
    arms = {"U": W_UNIFORM, "A": W_HAND, "B": tuple(w_learned)}
    res = {k: [] for k in arms}
    used = {k: 0 for k in arms}
    cap = False
    for s in EVAL_SEEDS:
        for (xs, ys, _t) in gen_tasks(s, EVAL_N, EVAL_K, EVAL_M):
            if time.time() - T0 > WALL_CAP_S:
                cap = True
                break
            for name, w in arms.items():
                ok, ev, _ = search(xs, ys, w, budget)
                res[name].append(1 if ok else 0)
                used[name] += ev
        if cap:
            break

    n = len(res["U"])
    rate = {k: sum(v) / n for k, v in res.items()}
    dBA = [res["B"][i] - res["A"][i] for i in range(n)]
    dBU = [res["B"][i] - res["U"][i] for i in range(n)]
    dAU = [res["A"][i] - res["U"][i] for i in range(n)]

    out = {
        "status": "CAP_HIT" if cap else "COMPLETED",
        "version": 2,
        "interpreter": sys.version.split()[0],
        "prereg_sha256": dumpsha(os.path.join(here, "PREREG-2X2-PROBE-V2.md")),
        "script_sha256": dumpsha(os.path.abspath(__file__)),
        "dev_union_solve_rate": dev_note,
        "selected_budget": budget,
        "train": {"tasks": len(train_tasks), "solved": train_solved,
                  "evals": train_evals, "rows": len(rows),
                  "positives": sum(y for _f, y in rows),
                  "w_learned": [round(v, 6) for v in w_learned]},
        "eval": {"task_instances": n, "budget_per_task": budget,
                 "solve_rate": {k: round(v, 4) for k, v in rate.items()},
                 "evals_used": used, "total_evals": sum(used.values()),
                 "delta_B_minus_A": round(rate["B"] - rate["A"], 4),
                 "delta_B_minus_A_ci95": [round(x, 4) for x in boot_ci(dBA)],
                 "delta_B_minus_U": round(rate["B"] - rate["U"], 4),
                 "delta_B_minus_U_ci95": [round(x, 4) for x in boot_ci(dBU)],
                 "delta_A_minus_U": round(rate["A"] - rate["U"], 4),
                 "delta_A_minus_U_ci95": [round(x, 4) for x in boot_ci(dAU)]},
        "wall_clock_s": round(time.time() - T0, 1),
    }
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    path = os.path.join(outdir, "probe-v2-%s.json" % stamp)
    with open(path, "w") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(out, indent=2))
    print("\nwrote", path)


if __name__ == "__main__":
    run()
