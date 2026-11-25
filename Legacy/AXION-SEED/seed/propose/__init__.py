"""UCB1 task-family proposer + EMA-20 difficulty band over L0-L5 (§2)."""
from __future__ import annotations
import math, random

class TaskProposer:
    def __init__(self, families: list[str], seed: int = 998, random_stream: bool = False) -> None:
        self.families = list(families)
        self.rnd = random.Random(seed)
        self.random_stream = random_stream
        self.counts = {f: 0 for f in families}
        self.rewards = {f: 0.0 for f in families}
        self.levels = {f: 1 for f in families}
        self.ema = {f: 0.7 for f in families}
        self.outside_streak = {f: 0 for f in families}
        self.total = 0

    def select(self) -> tuple[str, int]:
        if self.random_stream:
            fam = self.rnd.choice(self.families)
            return fam, self.rnd.randrange(6)
        for f in self.families:
            if self.counts[f] == 0:
                return f, self.levels[f]
        best_f = self.families[0]
        best_ucb = -1e9
        for f in self.families:
            mean_r = self.rewards[f] / self.counts[f]
            # Prefer intermediate competence progress + exploration bonus
            progress_signal = 1.0 - abs(mean_r - 0.7)
            ucb = progress_signal + math.sqrt(2.0 * math.log(max(1, self.total)) / self.counts[f])
            if ucb > best_ucb:
                best_ucb = ucb
                best_f = f
        return best_f, self.levels[best_f]

    def update(self, family: str, score: float) -> dict:
        self.total += 1
        self.counts[family] += 1
        self.rewards[family] += score
        alpha = 2.0 / (20.0 + 1.0)
        self.ema[family] = (1.0 - alpha) * self.ema[family] + alpha * score
        cur_ema = self.ema[family]
        if cur_ema > 0.8:
            self.outside_streak[family] = max(1, self.outside_streak[family] + 1)
            if self.outside_streak[family] >= 10:
                self.levels[family] = min(5, self.levels[family] + 1)
                self.outside_streak[family] = 0
        elif cur_ema < 0.6:
            self.outside_streak[family] = min(-1, self.outside_streak[family] - 1)
            if self.outside_streak[family] <= -10:
                self.levels[family] = max(0, self.levels[family] - 1)
                self.outside_streak[family] = 0
        else:
            self.outside_streak[family] = 0
        return {"family": family, "level": self.levels[family], "ema20": round(cur_ema, 4)}
