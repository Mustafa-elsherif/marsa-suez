"""A small network that looks at a cut-out and says whether a ship is in its middle."""

from __future__ import annotations

from functools import cache
from pathlib import Path

import numpy as np
import onnxruntime

MODEL = Path(__file__).resolve().parent / "model" / "judge.onnx"
BATCH = 512


def prepare(chips: np.ndarray) -> np.ndarray:
    """Brightness against the cut-out's own water, on a scale that keeps faint hulls visible."""
    x = chips.astype(np.float32)
    seen = np.where(x == 0, np.nan, x).reshape(len(x), -1)
    middle = np.full(len(x), 20.0, np.float32)
    some = np.isfinite(seen).any(1)
    if some.any():
        # The lower of the two middle values, as the network was trained with.
        ordered = np.sort(seen[some], axis=1)
        count = np.isfinite(ordered).sum(1)
        middle[some] = np.take_along_axis(ordered, ((count - 1) // 2)[:, None], 1)[:, 0]
    middle = middle[:, None, None]
    difference = np.where(x == 0, middle, x) - middle
    return (np.sign(difference) * np.log1p(np.abs(difference) / 6))[:, None]


@cache
def _session() -> onnxruntime.InferenceSession:
    options = onnxruntime.SessionOptions()
    options.log_severity_level = 3
    options.intra_op_num_threads = 1  # the network is small, waking threads costs more
    return onnxruntime.InferenceSession(str(MODEL), options, providers=["CPUExecutionProvider"])


def ship_probability(chips: np.ndarray) -> np.ndarray:
    """One number from 0 to 1 for every cut-out."""
    parts = [
        _session().run(None, {"chips": prepare(chips[i : i + BATCH])})[0]
        for i in range(0, len(chips), BATCH)
    ]
    return np.concatenate(parts) if parts else np.zeros(0, np.float32)
