from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .gates import matrix_for
from .simulator import QuantumState


SINGLE_QUBIT_GATES = {"I", "X", "Y", "Z", "H", "S", "T", "RX", "RY", "RZ", "P"}
CONTROLLED_GATES = {"CNOT": "X", "CZ": "Z", "CP": "P"}
TWO_QUBIT_GATES = {"SWAP"}


@dataclass(frozen=True)
class GateOperation:
    gate: str
    target: int
    control: int | None = None
    theta: float | None = None

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "GateOperation":
        gate = str(value.get("gate", "")).upper()
        if gate not in SINGLE_QUBIT_GATES | CONTROLLED_GATES.keys() | TWO_QUBIT_GATES:
            raise ValueError(f"Unsupported gate: {gate or '<empty>'}")
        target = int(value["target"])
        control = value.get("control")
        theta = value.get("theta")
        return cls(
            gate=gate,
            target=target,
            control=None if control is None else int(control),
            theta=None if theta is None else float(theta),
        )

    def label(self) -> str:
        if self.theta is None:
            return self.gate
        return f"{self.gate}({self.theta:.3f})"

    def as_dict(self) -> dict[str, Any]:
        return {
            "gate": self.gate,
            "target": self.target,
            "control": self.control,
            "theta": self.theta,
            "label": self.label(),
        }


class Circuit:
    def __init__(self, num_qubits: int, operations: Iterable[GateOperation] = ()) -> None:
        self.num_qubits = num_qubits
        self.operations = list(operations)

    def run(self, shots: int = 1024, seed: int | None = 7) -> dict[str, Any]:
        state = QuantumState(self.num_qubits)
        steps = [self._snapshot(state, None, 0)]
        for index, operation in enumerate(self.operations, start=1):
            self._apply(state, operation)
            steps.append(self._snapshot(state, operation, index))
        measurement = state.measure(shots=shots, seed=seed)
        return {
            "numQubits": self.num_qubits,
            "operations": [operation.as_dict() for operation in self.operations],
            "steps": steps,
            "counts": measurement.counts,
            "shots": measurement.shots,
        }

    def evolve(self) -> QuantumState:
        state = QuantumState(self.num_qubits)
        for operation in self.operations:
            self._apply(state, operation)
        return state

    def _apply(self, state: QuantumState, operation: GateOperation) -> None:
        if operation.gate in SINGLE_QUBIT_GATES:
            state.apply(operation.gate, operation.target, operation.theta)
            return
        if operation.control is None:
            raise ValueError(f"{operation.gate} requires a control qubit")
        if operation.gate == "SWAP":
            state.swap(operation.control, operation.target)
            return
        if operation.gate == "CP":
            state.apply_controlled_matrix(
                matrix_for("P", operation.theta),
                operation.control,
                operation.target,
            )
            return
        state.apply_controlled(
            CONTROLLED_GATES[operation.gate],
            operation.control,
            operation.target,
        )

    @staticmethod
    def _snapshot(
        state: QuantumState,
        operation: GateOperation | None,
        index: int,
    ) -> dict[str, Any]:
        snapshot = state.as_dict()
        snapshot.update(
            {
                "index": index,
                "operation": None if operation is None else operation.as_dict(),
                "label": "Initial |0...0>" if operation is None else operation.label(),
            }
        )
        return snapshot
