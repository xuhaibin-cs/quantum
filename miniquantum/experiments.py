from __future__ import annotations

import math
from typing import Any


EXPERIMENTS: dict[str, dict[str, Any]] = {
    "superposition": {
        "name": "Single-qubit superposition",
        "description": "Apply H to split |0> into equal |0> and |1> amplitudes.",
        "numQubits": 1,
        "operations": [{"gate": "H", "target": 0}],
    },
    "interference": {
        "name": "Phase interference",
        "description": "H-Z-H turns phase information into a deterministic bit flip.",
        "numQubits": 1,
        "operations": [
            {"gate": "H", "target": 0},
            {"gate": "Z", "target": 0},
            {"gate": "H", "target": 0},
        ],
    },
    "bell": {
        "name": "Bell entanglement",
        "description": "H and CNOT create (|00> + |11>) / sqrt(2).",
        "numQubits": 2,
        "operations": [
            {"gate": "H", "target": 0},
            {"gate": "CNOT", "control": 0, "target": 1},
        ],
    },
    "ghz": {
        "name": "Three-qubit GHZ state",
        "description": "One superposition is distributed across three correlated qubits.",
        "numQubits": 3,
        "operations": [
            {"gate": "H", "target": 0},
            {"gate": "CNOT", "control": 0, "target": 1},
            {"gate": "CNOT", "control": 1, "target": 2},
        ],
    },
    "rotation": {
        "name": "Bloch-sphere rotation",
        "description": "RY and RZ expose polar and phase motion on a single qubit.",
        "numQubits": 1,
        "operations": [
            {"gate": "RY", "target": 0, "theta": math.pi / 2},
            {"gate": "RZ", "target": 0, "theta": math.pi / 3},
        ],
    },
}
