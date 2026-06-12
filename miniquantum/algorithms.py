from __future__ import annotations

import math
from typing import Any

import numpy as np

from .circuit import Circuit, GateOperation
from .simulator import QuantumState


ALGORITHMS: dict[str, dict[str, Any]] = {
    "deutsch_jozsa": {
        "name": "Deutsch-Jozsa",
        "stage": 4,
        "concept": "Interference distinguishes a constant oracle from a balanced oracle.",
        "parameters": {"oracle": ["constant", "balanced"]},
    },
    "bernstein_vazirani": {
        "name": "Bernstein-Vazirani",
        "stage": 4,
        "concept": "A hidden bit string is recovered with one quantum oracle query.",
        "parameters": {"secret": ["101"]},
    },
    "grover": {
        "name": "Grover search",
        "stage": 4,
        "concept": "Phase marking and inversion about the mean amplify |11>.",
        "parameters": {"marked": ["11"]},
    },
    "qft": {
        "name": "Quantum Fourier Transform",
        "stage": 4,
        "concept": "Controlled phases encode a basis value into a phase gradient.",
        "parameters": {"input": ["101"]},
    },
    "teleportation": {
        "name": "Quantum teleportation",
        "stage": 3,
        "concept": "Entanglement, two measurements and classical corrections transfer a state.",
        "parameters": {"theta": math.pi / 3, "phi": math.pi / 4},
    },
}


def _operation(gate: str, target: int, control: int | None = None, theta: float | None = None) -> GateOperation:
    return GateOperation(gate=gate, target=target, control=control, theta=theta)


def algorithm_circuit(key: str, variant: str | None = None) -> tuple[Circuit, dict[str, Any]]:
    if key == "deutsch_jozsa":
        oracle = variant or "balanced"
        if oracle not in {"constant", "balanced"}:
            raise ValueError("Deutsch-Jozsa oracle must be constant or balanced")
        operations = [
            _operation("X", 1),
            _operation("H", 0),
            _operation("H", 1),
        ]
        if oracle == "balanced":
            operations.append(_operation("CNOT", target=1, control=0))
        operations.append(_operation("H", 0))
        return Circuit(2, operations), {
            "variant": oracle,
            "expected": "q0 = 0 for constant, q0 = 1 for balanced",
        }
    if key == "bernstein_vazirani":
        secret = variant or "101"
        if any(bit not in "01" for bit in secret) or not secret:
            raise ValueError("secret must be a non-empty binary string")
        ancilla = len(secret)
        operations = [_operation("X", ancilla)]
        operations.extend(_operation("H", qubit) for qubit in range(ancilla + 1))
        operations.extend(
            _operation("CNOT", target=ancilla, control=qubit)
            for qubit, bit in enumerate(secret)
            if bit == "1"
        )
        operations.extend(_operation("H", qubit) for qubit in range(ancilla))
        return Circuit(ancilla + 1, operations), {
            "variant": secret,
            "expected": f"input register measures {secret}",
        }
    if key == "grover":
        marked = variant or "11"
        if marked != "11":
            raise ValueError("the current two-qubit Grover demo marks 11")
        operations = [
            _operation("H", 0),
            _operation("H", 1),
            _operation("CZ", target=1, control=0),
            _operation("H", 0),
            _operation("H", 1),
            _operation("X", 0),
            _operation("X", 1),
            _operation("CZ", target=1, control=0),
            _operation("X", 0),
            _operation("X", 1),
            _operation("H", 0),
            _operation("H", 1),
        ]
        return Circuit(2, operations), {
            "variant": marked,
            "expected": "the marked state |11> has probability 1",
        }
    if key == "qft":
        basis = variant or "101"
        if len(basis) != 3 or any(bit not in "01" for bit in basis):
            raise ValueError("the current QFT demo expects a three-bit input")
        operations = [
            *[_operation("X", qubit) for qubit, bit in enumerate(basis) if bit == "1"],
            _operation("H", 0),
            _operation("CP", target=0, control=1, theta=math.pi / 2),
            _operation("CP", target=0, control=2, theta=math.pi / 4),
            _operation("H", 1),
            _operation("CP", target=1, control=2, theta=math.pi / 2),
            _operation("H", 2),
            _operation("SWAP", target=2, control=0),
        ]
        return Circuit(3, operations), {
            "variant": basis,
            "expected": "uniform probabilities with a phase gradient encoding integer 5",
        }
    raise ValueError(f"unknown circuit algorithm: {key}")


def run_algorithm(
    key: str,
    variant: str | None = None,
    shots: int = 1024,
    seed: int = 7,
) -> dict[str, Any]:
    if key == "teleportation":
        return teleportation_experiment(seed=seed)
    circuit, analysis = algorithm_circuit(key, variant)
    result = circuit.run(shots=shots, seed=seed)
    return {
        "key": key,
        "info": ALGORITHMS[key],
        "analysis": analysis,
        "result": result,
    }


def teleportation_experiment(
    theta: float = math.pi / 3,
    phi: float = math.pi / 4,
    seed: int = 7,
) -> dict[str, Any]:
    message = np.array(
        [math.cos(theta / 2), np.exp(1j * phi) * math.sin(theta / 2)],
        dtype=np.complex128,
    )
    amplitudes = np.zeros(8, dtype=np.complex128)
    amplitudes[0] = message[0]
    amplitudes[4] = message[1]
    state = QuantumState.from_amplitudes(amplitudes)
    snapshots = [{"label": "Prepare message", **state.as_dict()}]
    state.apply("H", 1)
    state.apply_controlled("X", 1, 2)
    snapshots.append({"label": "Create Bell pair q1-q2", **state.as_dict()})
    state.apply_controlled("X", 0, 1)
    state.apply("H", 0)
    snapshots.append({"label": "Alice entangles message", **state.as_dict()})

    branches = []
    rng = np.random.default_rng(seed)
    sampled = None
    branch_weights = []
    for first in (0, 1):
        first_state = state.copy()
        first_measurement = first_state.measure_qubit(0, forced_outcome=first)
        for second in (0, 1):
            branch = first_state.copy()
            second_measurement = branch.measure_qubit(1, forced_outcome=second)
            probability = first_measurement.probability * second_measurement.probability
            if second:
                branch.apply("X", 2)
            if first:
                branch.apply("Z", 2)
            receiver = branch.reduced_density_matrix(2)
            fidelity = float(np.real(np.vdot(message, receiver @ message)))
            entry = {
                "measurement": f"{first}{second}",
                "probability": probability,
                "correction": f"{'Z' if first else 'I'}{'X' if second else 'I'}",
                "receiver": branch.as_dict()["qubits"][2],
                "fidelity": fidelity,
            }
            branches.append(entry)
            branch_weights.append(probability)
    selected = int(rng.choice(len(branches), p=np.asarray(branch_weights) / sum(branch_weights)))
    sampled = branches[selected]
    return {
        "key": "teleportation",
        "info": ALGORITHMS["teleportation"],
        "message": {
            "theta": theta,
            "phi": phi,
            "bloch": {
                "x": float(math.sin(theta) * math.cos(phi)),
                "y": float(math.sin(theta) * math.sin(phi)),
                "z": float(math.cos(theta)),
            },
        },
        "snapshots": snapshots,
        "branches": branches,
        "sampledBranch": sampled,
    }
