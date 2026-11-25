"""Frozen task catalog (Appendix A & G2). Disjoint seed namespaces enforced."""
from __future__ import annotations
import hashlib, json, random

TRAIN_RANGE = (0, 1_000_000)
DEV_RANGE = (1_000_000, 2_000_000)
EVAL_RANGE = (9_000_000, 9_100_000)

DSL_OPS = ("inc", "dec", "double", "halve", "xor3", "swap")

def seed_split(seed: int) -> str:
    if TRAIN_RANGE[0] <= seed < TRAIN_RANGE[1]:
        return "train"
    if DEV_RANGE[0] <= seed < DEV_RANGE[1]:
        return "dev"
    if EVAL_RANGE[0] <= seed < EVAL_RANGE[1]:
        return "eval"
    raise ValueError(f"Seed {seed} outside frozen namespaces train/dev/eval")

def apply_dsl_op(op: str, val: int) -> int:
    val = val & 0xFFFF
    if op == "inc":
        return (val + 1) & 0xFFFF
    if op == "dec":
        return (val - 1) & 0xFFFF
    if op == "double":
        return (val << 1) & 0xFFFF
    if op == "halve":
        return (val >> 1) & 0xFFFF
    if op == "xor3":
        return (val ^ 3) & 0xFFFF
    if op == "swap":
        lo = val & 0xFF
        hi = (val >> 8) & 0xFF
        return ((lo << 8) | hi) & 0xFFFF
    raise ValueError(f"Unknown op: {op}")

def eval_dsl_prog(prog: list[str], x: int) -> int:
    cur = x & 0xFFFF
    for op in prog:
        cur = apply_dsl_op(op, cur)
    return cur

def generate_frozen_eval_seeds() -> dict:
    """200 tasks x 3 seeds = 600 eval seeds in [9_000_000, 9_100_000)."""
    out = {"parity": [], "dsl": [], "grid": [], "regime": []}
    base = 9_000_000
    for idx in range(600):
        s = base + idx * 137
        assert EVAL_RANGE[0] <= s < EVAL_RANGE[1]
        lvl = idx % 6
        if idx < 300:
            out["parity"].append({"seed": s, "level": lvl})
        else:
            out["dsl"].append({"seed": s, "level": lvl})
    for idx in range(120):
        s = 9_085_000 + idx * 53
        out["grid"].append({"seed": s, "level": idx % 6})
        out["regime"].append({"seed": s + 17, "level": idx % 6})
    return out

def make_family_task(seed: int, family: str = "parity", level: int = 1) -> dict:
    split = seed_split(seed)
    level = max(0, min(5, int(level)))
    rnd = random.Random(seed)
    task_id = f"{family}_L{level}_s{seed}"

    if family == "parity":
        # L0..L5 scale mask arity (1..4 active bits) and example count (256..96)
        arity_map = [1, 2, 2, 3, 3, 4]
        n_ex_map = [256, 224, 192, 192, 160, 128]
        arity = arity_map[level]
        n_ex = n_ex_map[level]
        bits_idx = sorted(rnd.sample(range(16), arity))
        mask = 0
        for b in bits_idx:
            mask |= (1 << b)
        examples = []
        for _ in range(n_ex):
            x = [rnd.getrandbits(1) for _ in range(16)]
            val = sum((x[i] << i) for i in range(16))
            y = (val & mask).bit_count() & 1
            examples.append([x, y])
        eval_inputs = [[rnd.getrandbits(1) for _ in range(16)] for _ in range(512)]
        input_sig = hashlib.sha256(json.dumps(eval_inputs, separators=(",", ":")).encode()).hexdigest()
        return {
            "public": {
                "task_id": task_id,
                "task": "parity",
                "split": split,
                "seed": seed,
                "level": level,
                "n_bits": 16,
                "examples": examples,
                "eval_inputs": eval_inputs,
                "query": "full",
                "input_sha256": input_sig,
            },
            "secret": {"task_id": task_id, "task": "parity", "rule_mask": mask},
        }

    if family == "dsl":
        depth = 1 if level <= 1 else (2 if level <= 3 else 3)
        prog = [rnd.choice(DSL_OPS) for _ in range(depth)]
        io_pairs = []
        for _ in range(8):
            x = rnd.randrange(4, 250)
            io_pairs.append([x, eval_dsl_prog(prog, x)])
        heldout_inputs = [rnd.randrange(1, 500) for _ in range(16)]
        heldout_outputs = [eval_dsl_prog(prog, x) for x in heldout_inputs]
        input_sig = hashlib.sha256(json.dumps([io_pairs, heldout_inputs]).encode()).hexdigest()
        return {
            "public": {
                "task_id": task_id,
                "task": "dsl",
                "split": split,
                "seed": seed,
                "level": level,
                "ops": list(DSL_OPS),
                "max_depth": 3,
                "io_pairs": io_pairs,
                "eval_inputs": heldout_inputs,
                "input_sha256": input_sig,
            },
            "secret": {"task_id": task_id, "task": "dsl", "program": prog, "expected": heldout_outputs},
        }

    if family == "grid":
        size = 8
        n_walls = level * 2
        all_cells = [(r, c) for r in range(size) for c in range(size)]
        walls = [list(c) for c in rnd.sample(all_cells, n_walls)]
        wall_set = {tuple(w) for w in walls}
        free = [c for c in all_cells if c not in wall_set]
        pairs = []
        for _ in range(25):
            s, g = rnd.sample(free, 2)
            pairs.append({"start": list(s), "goal": list(g)})
        return {
            "public": {
                "task_id": task_id,
                "task": "grid",
                "split": split,
                "seed": seed,
                "level": level,
                "size": size,
                "walls": walls,
                "eval_pairs": pairs,
                "max_steps": 40,
                "input_sha256": hashlib.sha256(json.dumps([walls, pairs]).encode()).hexdigest(),
            },
            "secret": {"task_id": task_id, "task": "grid", "walls": walls, "eval_pairs": pairs, "size": size},
        }

    if family == "regime":
        length = 240
        switch_at = rnd.randrange(70, 170)
        # 2-state Markov generator over alphabet 4 switching transition bias at switch_at
        p1 = [[0.65, 0.15, 0.10, 0.10], [0.10, 0.65, 0.15, 0.10], [0.10, 0.10, 0.65, 0.15], [0.15, 0.10, 0.10, 0.65]]
        p2 = [[0.10, 0.15, 0.65, 0.10], [0.10, 0.10, 0.15, 0.65], [0.65, 0.10, 0.10, 0.15], [0.15, 0.65, 0.10, 0.10]]
        stream = [rnd.randrange(4)]
        for t in range(1, length):
            row = (p1 if t < switch_at else p2)[stream[-1]]
            u = rnd.random()
            acc = 0.0
            sym = 3
            for k, pk in enumerate(row):
                acc += pk
                if u <= acc:
                    sym = k
                    break
            stream.append(sym)
        return {
            "public": {
                "task_id": task_id,
                "task": "regime",
                "split": split,
                "seed": seed,
                "level": level,
                "alphabet": 4,
                "stream": stream,
                "input_sha256": hashlib.sha256(json.dumps(stream).encode()).hexdigest(),
            },
            "secret": {"task_id": task_id, "task": "regime", "stream": stream, "switch_at": switch_at},
        }

    raise ValueError(f"Unknown task family: {family}")

def make_g2_instance(task_type: str, idx: int) -> dict:
    """6 terminal types (T1..T6) x 10 instances + GUI target."""
    seed = 50_000 + (hash(task_type) % 10_000) * 31 + idx
    rnd = random.Random(seed)
    task_id = f"G2_{task_type}_{idx:02d}"
    if task_type == "T1":
        dirs = [f"tree_{idx}/sub_{a}/leaf_{b}" for a in range(2) for b in range(2)]
        spec = {"task_id": task_id, "task": "cua_term", "type": "T1", "dirs": dirs}
        return {"public": spec, "secret": spec}
    if task_type == "T2":
        lines = [f"alpha-{seed}-{k}" for k in range(4)]
        spec = {"task_id": task_id, "task": "cua_term", "type": "T2", "path": "out/spec.txt", "lines": lines}
        return {"public": spec, "secret": spec}
    if task_type == "T3":
        mapping = {f"raw_{k}.dat": f"clean_{k:02d}.txt" for k in range(3)}
        spec = {"task_id": task_id, "task": "cua_term", "type": "T3", "renames": mapping}
        return {"public": spec, "secret": spec}
    if task_type == "T4":
        initial = [f"item_{rnd.randrange(10,99)}" for _ in range(4)]
        extra = [f"item_{rnd.randrange(10,99)}" for _ in range(3)]
        spec = {"task_id": task_id, "task": "cua_term", "type": "T4", "path": "list.txt", "initial": initial, "append": extra}
        return {"public": spec, "secret": {"task_id": task_id, "task": "cua_term", "type": "T4", "path": "list.txt", "expected": sorted(initial + extra)}}
    if task_type == "T5":
        payload = f"precious-{seed}"
        spec = {"task_id": task_id, "task": "cua_term", "type": "T5", "target": "live.cfg", "backup": "backup/live.cfg.bak", "payload": payload}
        return {"public": spec, "secret": spec}
    if task_type == "T6":
        a, b = rnd.randrange(3, 15), rnd.randrange(3, 15)
        buggy_code = "def compute(x, y):\n    return x - y\n"
        test_code = f"import unittest\nfrom app_mod import compute\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(compute({a}, {b}), {a + b})\nif __name__ == '__main__':\n    unittest.main()\n"
        test_sha = hashlib.sha256(test_code.encode()).hexdigest()
        pub = {"task_id": task_id, "task": "cua_term", "type": "T6", "src_file": "app_mod.py", "test_file": "test_app.py", "buggy_code": buggy_code, "test_code": test_code}
        sec = {"task_id": task_id, "task": "cua_term", "type": "T6", "test_file": "test_app.py", "test_sha256": test_sha}
        return {"public": pub, "secret": sec}
    if task_type == "GUI":
        seq = rnd.sample(["btn_0", "btn_1", "btn_2", "btn_3", "btn_4", "btn_5"], 6)
        pub = {"task_id": task_id, "task": "cua_gui", "type": "GUI", "width": 320, "height": 240, "target_order": seq}
        return {"public": pub, "secret": pub}
    raise ValueError(task_type)
