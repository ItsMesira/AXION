#!/usr/bin/env python3
"""Equal-information guidance probe v4 (arms R / S / A / B / O) — engine spec.

Implements review-probe/PREREG-2X2-PROBE-V4.md exactly. Stdlib only.
"""

import hashlib
import heapq
import json
import os
import random
import sys
import time

# ---------------------------------------------------------------- frozen config
LIST_OPS = ("rev", "rot1", "rot3", "swend", "swpairs")
RED_OPS = ("sum", "max", "min", "len", "first", "last", "count_even", "span", "headlast")
INT_OPS = (("add", 1), ("add", 2), ("add", 3), ("add", 5), ("add", 7),
           ("mul", 2), ("mul", 3), ("neg", 0), ("abs", 0))

MAX_CHAIN = 4
MAX_ICHAIN = 3
N_EXAMPLES = 6
LIST_LEN = 6
VAL_MAX = 100

W_HAND = (100.0, 5.0, 8.0, 2.0, 5.0, 1.0)

TRAIN_SEED0 = 43001
TRAIN_N = 60
TRAIN_BUDGET = 4000
TRAIN_K = (1, 2)
TRAIN_M = (0, 1)

DEV_SEEDS = (43001, 43002, 43003, 43004, 43005, 43006,
             43007, 43008, 43009, 43010, 43011, 43012)
DEV_BUDGETS = (1500, 3000, 6000)

EVAL_SEEDS = (45001, 45002, 45003)
EVAL_N = 32
EVAL_K = (2, 3, 4)
EVAL_M = (1, 2, 3)

RIDGE_LAMBDA = 1.0
WALL_CAP_S = 900
T0 = time.time()


# ---------------------------------------------------------------- semantics
def apply_list(op, x):
    if op == "rev":
        return tuple(reversed(x))
    if op == "rot1":
        return x[1:] + x[:1]
    if op == "rot3":
        return x[3:] + x[:3]
    if op == "swend":
        return (x[-1],) + x[1:-1] + (x[0],)
    # swpairs
    return tuple(x[i + 1] if i % 2 == 0 else x[i - 1] for i in range(len(x)))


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
    return x[0] + x[-1]


def apply_int(op, v):
    kind, k = op
    if kind == "add":
        return v + k
    if kind == "mul":
        return v * k
    if kind == "neg":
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


def child_sig(parent, child, sig):
    """Signature of a child derived from the parent's output signature (exact)."""
    pk, pc, pr, pi = parent
    ck, cc, cr, ci = child
    if ck == "list":
        op = cc[-1]
        return tuple(apply_list(op, v) for v in sig)
    if cr is not None and ci == ():
        return tuple(apply_red(cr, v) for v in sig)
    op = ci[-1]
    return tuple(apply_int(op, v) for v in sig)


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


# ---------------------------------------------------------------- oracle path
def on_path(node, target):
    tchain, tred, tichain = target
    kind, chain, red, ichain = node
    if kind == "list":
        return len(chain) <= len(tchain) and tuple(tchain[:len(chain)]) == chain
    return chain == tchain and red == tred and tuple(tichain[:len(ichain)]) == ichain


# ---------------------------------------------------------------- tasks
def gen_task(rng, ks, ms):
    while True:
        xs = [tuple(rng.randrange(VAL_MAX) for _ in range(LIST_LEN)) for _ in range(N_EXAMPLES)]
        chain = tuple(rng.choice(LIST_OPS) for _ in range(rng.choice(ks)))
        red = rng.choice(RED_OPS)
        ichain = tuple(rng.choice(INT_OPS) for _ in range(rng.choice(ms)))
        tgt = (chain, red, ichain)
        ys = eval_sig(("int",) + tgt, xs)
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
def search(xs, ys, arm, budget, target=None, seed=0):
    """arm in {"R","S","A","B","O"}. Returns (solved, evals, frontier_exhausted)."""
    rng = random.Random(seed)
    start = ("list", (), None, ())
    sig0 = tuple(xs)
    pushed = {start}
    seen = set()
    counter = 0
    heap = []

    def prio(node, sig, first=False):
        if arm == "R":
            return rng.random()
        f = features(sig, ys, node_size(node))
        if arm == "S":
            return f[5]
        if arm == "A":
            return dot(W_HAND, f)
        if arm == "B":
            return dot(W_LEARNED, f)
        return (1000.0 if on_path(node, target) else 0.0) + 100.0 * f[0] + f[5]

    # min-heap: negate so that the highest score is popped first (arms R/S/A/B/O)
    heapq.heappush(heap, (-prio(start, sig0, True), counter, start, sig0))
    evals = 0
    while heap and evals < budget:
        _, _, node, sig = heapq.heappop(heap)
        key = (node[0], sig)
        if key in seen:
            continue
        seen.add(key)
        evals += 1
        if sig == ys:
            return True, evals, False
        for ch in children(node):
            if ch in pushed:
                continue
            csig = child_sig(node, ch, sig)
            if (ch[0], csig) in seen:
                continue
            pushed.add(ch)
            counter += 1
            heapq.heappush(heap, (-prio(ch, csig), counter, ch, csig))
    return False, evals, not heap


def collect_train(xs, ys, budget, seed=0):
    """Random-order search; returns rows labelled on-path."""
    rng = random.Random(seed)
    start = ("list", (), None, ())
    sig0 = tuple(xs)
    pushed = {start}
    seen = set()
    parent = {}
    rowmap = {}
    counter = 0
    heap = [(rng.random(), counter, start, sig0)]
    evals = 0
    win = None
    while heap and evals < budget:
        _, _, node, sig = heapq.heappop(heap)
        key = (node[0], sig)
        if key in seen:
            continue
        seen.add(key)
        evals += 1
        rowmap[node] = features(sig, ys, node_size(node))
        if sig == ys:
            win = node
            break
        for ch in children(node):
            if ch in pushed:
                continue
            csig = child_sig(node, ch, sig)
            if (ch[0], csig) in seen:
                continue
            pushed.add(ch)
            parent.setdefault(ch, node)
            counter += 1
            heapq.heappush(heap, (rng.random(), counter, ch, csig))
    onpath = set()
    if win is not None:
        cur = win
        while cur is not None:
            onpath.add(cur)
            cur = parent.get(cur)
    return (win is not None), evals, [(f, 1 if n in onpath else 0) for n, f in rowmap.items()]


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


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


W_LEARNED = (0.0,) * 6


# ---------------------------------------------------------------- main
def run():
    global W_LEARNED
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = os.path.join(here, "output")
    os.makedirs(outdir, exist_ok=True)

    # ---- dev gate
    dev = []
    for s in DEV_SEEDS:
        dev.append(gen_tasks(s, 1, EVAL_K, EVAL_M)[0])
    gate_rows = {}
    for budget in DEV_BUDGETS:
        sS = sO = 0
        exhausted = 0
        for i, (xs, ys, tgt) in enumerate(dev):
            ok_s, _e, ex_s = search(xs, ys, "S", budget, seed=i)
            ok_o, _e2, _ = search(xs, ys, "O", budget, tgt, seed=i)
            sS += 1 if ok_s else 0
            sO += 1 if ok_o else 0
            exhausted += 1 if ex_s else 0
        gate_rows[budget] = {"s_S": sS / len(dev), "s_O": sO / len(dev),
                             "frontier_exhausted_count": exhausted}
    budget = min(DEV_BUDGETS, key=lambda b: abs(gate_rows[b]["s_S"] - 0.25))
    g = gate_rows[budget]
    gate_ok = (0.03 <= g["s_S"] <= 0.45) and (g["s_O"] >= 0.50) and \
              (g["frontier_exhausted_count"] <= len(dev) // 2)

    if not gate_ok:
        out = {"status": "STOPPED_GATE_INVALID", "version": 4,
               "dev_gate": {str(k): v for k, v in gate_rows.items()},
               "selected_budget": budget,
               "gate_ok": gate_ok,
               "note": "instrument gate failed; no evaluation run performed; no fifth family",
               "wall_clock_s": round(time.time() - T0, 1)}
        with open(os.path.join(outdir, "probe-v4-stopped.json"), "w") as fh:
            json.dump(out, fh, indent=2)
        print(json.dumps(out, indent=2))
        return

    # ---- train arm B
    train = []
    for i in range(TRAIN_N):
        train.extend(gen_tasks(TRAIN_SEED0 + i, 1, TRAIN_K, TRAIN_M))
    rows = []
    train_evals = 0
    train_solved = 0
    for i, (xs, ys, _t) in enumerate(train):
        ok, ev, r = collect_train(xs, ys, TRAIN_BUDGET, seed=i)
        train_evals += ev
        train_solved += 1 if ok else 0
        rows.extend(r)
    W_LEARNED = tuple(ridge(rows))

    # ---- evaluation
    arms = ("R", "S", "A", "B", "O")
    res = {a: [] for a in arms}
    cost = {a: [] for a in arms}
    used = {a: 0 for a in arms}
    depth_break = {}
    cap = False

    for si, s in enumerate(EVAL_SEEDS):
        for ti, (xs, ys, tgt) in enumerate(gen_tasks(s, EVAL_N, EVAL_K, EVAL_M)):
            if time.time() - T0 > WALL_CAP_S:
                cap = True
                break
            depth = len(tgt[0]) + 1 + len(tgt[2])
            for a in arms:
                ok, ev, _ = search(xs, ys, a, budget, tgt, seed=si * 1000 + ti)
                res[a].append(1 if ok else 0)
                used[a] += ev
                if ok:
                    cost[a].append(ev)
            depth_break.setdefault(depth, {a: [0, 0] for a in arms})
            for a in arms:
                depth_break[depth][a][0] += res[a][-1]
                depth_break[depth][a][1] += 1
        if cap:
            break

    n = len(res["R"])
    rate = {a: sum(v) / n for a, v in res.items()}
    med = {a: (sorted(v)[len(v) // 2] if v else None) for a, v in cost.items()}
    pairs = {k: [res[k[0]][i] - res[k[1]][i] for i in range(n)]
             for k in (("B", "A"), ("B", "S"), ("A", "S"), ("S", "R"), ("O", "B"))}

    out = {
        "status": "CAP_HIT" if cap else "COMPLETED",
        "version": 4,
        "interpreter": sys.version.split()[0],
        "prereg_sha256": sha(os.path.join(here, "PREREG-2X2-PROBE-V4.md")),
        "script_sha256": sha(os.path.abspath(__file__)),
        "dev_gate": {str(k): v for k, v in gate_rows.items()},
        "selected_budget": budget,
        "train": {"tasks": len(train), "solved": train_solved, "evals": train_evals,
                  "rows": len(rows), "positives": sum(y for _f, y in rows),
                  "w_learned": [round(v, 6) for v in W_LEARNED]},
        "eval": {
            "task_instances": n,
            "solve_rate": {a: round(r, 4) for a, r in rate.items()},
            "median_evals_to_solve": med,
            "solved_counts": {a: len(cost[a]) for a in arms},
            "evals_used": used,
            "total_evals": sum(used.values()),
            "deltas": {("%s-%s" % k): [round(rate[k[0]] - rate[k[1]], 4),
                                       [round(x, 4) for x in boot_ci(pairs[k])]]
                       for k in pairs},
            "oracle_gap": round(rate["O"] - max(rate["A"], rate["B"]), 4),
            "by_depth": {str(d): {a: v[0] for a, v in dd.items()} for d, dd in sorted(depth_break.items())},
            "by_depth_n": {str(d): dd["R"][1] for d, dd in sorted(depth_break.items())},
        },
        "wall_clock_s": round(time.time() - T0, 1),
    }
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    path = os.path.join(outdir, "probe-v4-%s.json" % stamp)
    with open(path, "w") as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps(out, indent=2))
    print("\nwrote", path)


if __name__ == "__main__":
    run()
