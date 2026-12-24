"""Trains the judge from the labels in labels.npz and writes marsa/model/judge.onnx.

python train/train.py --check   only measures it: five folds, no day in two of them
python train/train.py           measures it, trains on everything and writes the model

About five minutes on two processor cores.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional

from marsa.judge import MODEL, prepare

LABELS = Path(__file__).with_name("labels.npz")
FOLDS, EPOCHS, BATCH, VOTERS = 5, 45, 64, 3


class Judge(nn.Module):
    """Four rounds of convolution, 48 pixels down to 3. 40 thousand weights."""

    def __init__(self) -> None:
        super().__init__()
        layers: list[nn.Module] = []
        for wide, wider in ((1, 12), (12, 24), (24, 36), (36, 48)):
            layers += [nn.Conv2d(wide, wider, 3, padding=1), nn.BatchNorm2d(wider)]
            layers += [nn.ReLU(), nn.MaxPool2d(2)]
        self.see = nn.Sequential(*layers)
        self.decide = nn.Sequential(
            nn.Flatten(), nn.Dropout(0.3), nn.Linear(48 * 9, 32), nn.ReLU(), nn.Linear(32, 1)
        )

    def forward(self, chips: torch.Tensor) -> torch.Tensor:
        return self.decide(self.see(chips))[:, 0]


class Vote(nn.Module):
    """The mean opinion of networks that started from different random weights."""

    def __init__(self, judges: list[Judge]) -> None:
        super().__init__()
        self.judges = nn.ModuleList(judges)

    def forward(self, chips: torch.Tensor) -> torch.Tensor:
        return torch.stack([torch.sigmoid(j(chips)) for j in self.judges]).mean(0)


def vary(chips: torch.Tensor) -> torch.Tensor:
    """A ship is a ship upside down, mirrored, a little to the side, and in other light."""
    chips = torch.rot90(chips, int(torch.randint(4, (1,))), (2, 3))
    if torch.rand(1) < 0.5:
        chips = chips.flip(3)
    down, right = (int(s) for s in torch.randint(-3, 4, (2,)))
    chips = torch.roll(chips, (down, right), (2, 3))
    light = 0.8 + 0.4 * torch.rand(len(chips), 1, 1, 1)
    return chips * light + 0.06 * torch.randn_like(chips)


def fit(chips: torch.Tensor, ship: torch.Tensor, seed: int) -> Judge:
    torch.manual_seed(seed)
    judge = Judge()
    steps = EPOCHS * (len(ship) // BATCH + 1)
    optimiser = torch.optim.AdamW(judge.parameters(), weight_decay=1e-3)
    pace = torch.optim.lr_scheduler.OneCycleLR(optimiser, 4e-3, total_steps=steps)
    for _ in range(EPOCHS):
        judge.train()
        for some in torch.randperm(len(ship)).split(BATCH):
            if len(some) > 3:
                says = judge(vary(chips[some]))
                loss = functional.binary_cross_entropy_with_logits(says, ship[some])
                optimiser.zero_grad()
                loss.backward()
                optimiser.step()
            pace.step()
    return judge.eval()


def check(chips: torch.Tensor, ship: torch.Tensor, day: np.ndarray) -> None:
    days = np.unique(day)
    fold_of = dict(zip(days, np.random.default_rng(0).integers(0, FOLDS, len(days)), strict=True))
    fold = np.array([fold_of[d] for d in day])
    chance = np.zeros(len(day))
    for k in range(FOLDS):
        judge = fit(chips[fold != k], ship[fold != k], seed=0)
        with torch.no_grad():
            chance[fold == k] = torch.sigmoid(judge(chips[fold == k])).numpy()
    truth, says = ship.numpy() > 0.5, chance > 0.5
    print(
        f"{len(day)} cut-outs from {len(days)} days, {truth.sum()} of them ships. "
        f"Right: {(says == truth).mean():.1%}, "
        f"ships kept: {(says & truth).sum() / truth.sum():.1%}, "
        f"marks that are ships: {(says & truth).sum() / says.sum():.1%}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    only_check = parser.parse_args().check
    with np.load(LABELS) as z:
        chips = torch.from_numpy(prepare(z["chips"]))
        ship = torch.from_numpy(z["ship"].astype(np.float32))
        day = z["day"]
    check(chips, ship, day)
    if only_check:
        return
    vote = Vote([fit(chips, ship, seed) for seed in range(VOTERS)]).eval()
    size = {0: "marks"}
    torch.onnx.export(
        vote,
        (torch.zeros(2, 1, 48, 48),),
        str(MODEL),
        input_names=["chips"],
        output_names=["ship"],
        dynamic_axes={"chips": size, "ship": size},
        opset_version=17,
        dynamo=False,
    )
    print(f"wrote {MODEL}")


if __name__ == "__main__":
    main()
