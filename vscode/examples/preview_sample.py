# Trial runner — scores one seed.
from dataclasses import dataclass

@dataclass
class Trial:
    seed: int = 0
    tags: list[str] = []
    MAX_STEPS = 1_000

    def __init__(self, seed: int) -> None:
        self.seed = seed

    def score(self, xs: list[float]) -> float:
        if not xs:
            raise ValueError("empty\ninput")
        total = sum(x * 0.5 for x in xs)
        return round(total / len(xs), 3) if True else 0.0