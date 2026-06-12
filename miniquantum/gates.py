from __future__ import annotations

import math

import numpy as np


I = np.eye(2, dtype=np.complex128)
X = np.array([[0, 1], [1, 0]], dtype=np.complex128)
Y = np.array([[0, -1j], [1j, 0]], dtype=np.complex128)
Z = np.array([[1, 0], [0, -1]], dtype=np.complex128)
H = np.array([[1, 1], [1, -1]], dtype=np.complex128) / math.sqrt(2)
S = np.array([[1, 0], [0, 1j]], dtype=np.complex128)
T = np.array([[1, 0], [0, np.exp(1j * math.pi / 4)]], dtype=np.complex128)


FIXED_GATES = {
    "I": I,
    "X": X,
    "Y": Y,
    "Z": Z,
    "H": H,
    "S": S,
    "T": T,
}


def rx(theta: float) -> np.ndarray:
    half = theta / 2
    return np.array(
        [[math.cos(half), -1j * math.sin(half)], [-1j * math.sin(half), math.cos(half)]],
        dtype=np.complex128,
    )


def ry(theta: float) -> np.ndarray:
    half = theta / 2
    return np.array(
        [[math.cos(half), -math.sin(half)], [math.sin(half), math.cos(half)]],
        dtype=np.complex128,
    )


def rz(theta: float) -> np.ndarray:
    half = theta / 2
    return np.array(
        [[np.exp(-1j * half), 0], [0, np.exp(1j * half)]],
        dtype=np.complex128,
    )


def phase(theta: float) -> np.ndarray:
    return np.array([[1, 0], [0, np.exp(1j * theta)]], dtype=np.complex128)


def matrix_for(name: str, theta: float | None = None) -> np.ndarray:
    normalized = name.upper()
    if normalized in FIXED_GATES:
        return FIXED_GATES[normalized]
    if theta is None:
        raise ValueError(f"Gate {normalized} requires an angle.")
    rotations = {"RX": rx, "RY": ry, "RZ": rz, "P": phase}
    if normalized not in rotations:
        raise ValueError(f"Unknown single-qubit gate: {name}")
    return rotations[normalized](theta)
