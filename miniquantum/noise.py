from __future__ import annotations

import math
from typing import Any

import numpy as np

from .density import DensityMatrix
from .gates import I, X, Y, Z
from .simulator import QuantumState


NOISE_CHANNELS = {
    "bit_flip": {
        "name": "Bit flip",
        "description": "With probability p, apply X and exchange |0> with |1>.",
    },
    "phase_flip": {
        "name": "Phase flip",
        "description": "With probability p, apply Z and reverse relative phase.",
    },
    "depolarizing": {
        "name": "Depolarizing",
        "description": "Replace directional information with isotropic Pauli noise.",
    },
    "amplitude_damping": {
        "name": "Amplitude damping",
        "description": "Model energy relaxation from |1> toward |0>.",
    },
    "phase_damping": {
        "name": "Phase damping",
        "description": "Remove coherence while preserving basis populations.",
    },
}


def kraus_operators(channel: str, probability: float) -> list[np.ndarray]:
    if channel not in NOISE_CHANNELS:
        raise ValueError(f"unknown noise channel: {channel}")
    if not 0.0 <= probability <= 1.0:
        raise ValueError("noise probability must be between 0 and 1")
    p = probability
    if channel == "bit_flip":
        return [math.sqrt(1 - p) * I, math.sqrt(p) * X]
    if channel == "phase_flip":
        return [math.sqrt(1 - p) * I, math.sqrt(p) * Z]
    if channel == "depolarizing":
        return [
            math.sqrt(1 - p) * I,
            math.sqrt(p / 3) * X,
            math.sqrt(p / 3) * Y,
            math.sqrt(p / 3) * Z,
        ]
    if channel == "amplitude_damping":
        return [
            np.array([[1, 0], [0, math.sqrt(1 - p)]], dtype=np.complex128),
            np.array([[0, math.sqrt(p)], [0, 0]], dtype=np.complex128),
        ]
    return [
        np.array([[1, 0], [0, math.sqrt(1 - p)]], dtype=np.complex128),
        np.array([[0, 0], [0, math.sqrt(p)]], dtype=np.complex128),
    ]


def noise_experiment(
    channel: str,
    probability: float,
    preparation: str = "plus",
    target: int = 0,
) -> dict[str, Any]:
    if preparation == "plus":
        ideal = QuantumState(1)
        ideal.apply("H", 0)
    elif preparation == "one":
        ideal = QuantumState(1)
        ideal.apply("X", 0)
    elif preparation == "bell":
        ideal = QuantumState(2)
        ideal.apply("H", 0)
        ideal.apply_controlled("X", 0, 1)
    else:
        raise ValueError(f"unknown preparation: {preparation}")
    density = DensityMatrix.from_state(ideal)
    before = density.as_dict()
    density.apply_channel(kraus_operators(channel, probability), target)
    after = density.as_dict()
    return {
        "channel": channel,
        "channelInfo": NOISE_CHANNELS[channel],
        "probability": probability,
        "preparation": preparation,
        "target": target,
        "before": before,
        "after": after,
        "fidelity": density.fidelity_with_pure_state(ideal),
    }
