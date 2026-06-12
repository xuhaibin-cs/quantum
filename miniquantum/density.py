from __future__ import annotations

import math
from typing import Any, Iterable

import numpy as np

from .gates import I, X, Y, Z, matrix_for
from .simulator import QuantumState


def _clean(value: float) -> float:
    return 0.0 if math.isclose(value, 0.0, abs_tol=1e-12) else value


def expanded_single_qubit_operator(
    matrix: np.ndarray,
    num_qubits: int,
    target: int,
) -> np.ndarray:
    if not 0 <= target < num_qubits:
        raise ValueError(f"qubit {target} is outside 0..{num_qubits - 1}")
    factors = [matrix if qubit == target else I for qubit in range(num_qubits)]
    operator = factors[0]
    for factor in factors[1:]:
        operator = np.kron(operator, factor)
    return operator


class DensityMatrix:
    """Small density-matrix simulator for mixed states and noise channels."""

    def __init__(self, num_qubits: int, matrix: np.ndarray | None = None) -> None:
        if not 1 <= num_qubits <= 6:
            raise ValueError("num_qubits must be between 1 and 6")
        self.num_qubits = num_qubits
        dimension = 2**num_qubits
        if matrix is None:
            self.matrix = np.zeros((dimension, dimension), dtype=np.complex128)
            self.matrix[0, 0] = 1
        else:
            value = np.asarray(matrix, dtype=np.complex128)
            if value.shape != (dimension, dimension):
                raise ValueError("density matrix has the wrong shape")
            self.matrix = value.copy()
            self._validate()

    @classmethod
    def from_state(cls, state: QuantumState) -> "DensityMatrix":
        matrix = np.outer(state.amplitudes, state.amplitudes.conj())
        return cls(state.num_qubits, matrix)

    def copy(self) -> "DensityMatrix":
        return DensityMatrix(self.num_qubits, self.matrix)

    def apply(self, gate: str, target: int, theta: float | None = None) -> None:
        unitary = expanded_single_qubit_operator(
            matrix_for(gate, theta),
            self.num_qubits,
            target,
        )
        self.matrix = unitary @ self.matrix @ unitary.conj().T

    def apply_channel(self, kraus: Iterable[np.ndarray], target: int) -> None:
        result = np.zeros_like(self.matrix)
        for operator in kraus:
            expanded = expanded_single_qubit_operator(operator, self.num_qubits, target)
            result += expanded @ self.matrix @ expanded.conj().T
        self.matrix = result
        self._validate()

    def probabilities(self) -> np.ndarray:
        return np.real(np.diag(self.matrix))

    def purity(self) -> float:
        return _clean(float(np.real(np.trace(self.matrix @ self.matrix))))

    def reduced_density_matrix(self, qubit: int) -> np.ndarray:
        if not 0 <= qubit < self.num_qubits:
            raise ValueError(f"qubit {qubit} is outside 0..{self.num_qubits - 1}")
        tensor = self.matrix.reshape([2] * (2 * self.num_qubits))
        current_qubits = list(range(self.num_qubits))
        for traced_qubit in reversed(range(self.num_qubits)):
            if traced_qubit == qubit:
                continue
            position = current_qubits.index(traced_qubit)
            tensor = np.trace(tensor, axis1=position, axis2=position + len(current_qubits))
            current_qubits.pop(position)
        return tensor.reshape(2, 2)

    def bloch_vector(self, qubit: int) -> tuple[float, float, float]:
        reduced = self.reduced_density_matrix(qubit)
        values = [
            float(np.real(np.trace(reduced @ pauli)))
            for pauli in (X, Y, Z)
        ]
        return tuple(_clean(value) for value in values)  # type: ignore[return-value]

    def fidelity_with_pure_state(self, state: QuantumState) -> float:
        if state.num_qubits != self.num_qubits:
            raise ValueError("state and density matrix sizes must match")
        value = np.vdot(state.amplitudes, self.matrix @ state.amplitudes)
        return _clean(float(np.real(value)))

    def as_dict(self) -> dict[str, Any]:
        matrix = [
            [
                {"real": _clean(float(value.real)), "imag": _clean(float(value.imag))}
                for value in row
            ]
            for row in self.matrix
        ]
        qubits = []
        for qubit in range(self.num_qubits):
            x, y, z = self.bloch_vector(qubit)
            reduced = self.reduced_density_matrix(qubit)
            qubits.append(
                {
                    "index": qubit,
                    "bloch": {"x": x, "y": y, "z": z},
                    "purity": _clean(float(np.real(np.trace(reduced @ reduced)))),
                }
            )
        return {
            "matrix": matrix,
            "probabilities": [_clean(float(value)) for value in self.probabilities()],
            "purity": self.purity(),
            "qubits": qubits,
        }

    def _validate(self) -> None:
        if not np.allclose(self.matrix, self.matrix.conj().T, atol=1e-10):
            raise ValueError("density matrix must be Hermitian")
        if not np.isclose(np.trace(self.matrix), 1.0, atol=1e-10):
            raise ValueError("density matrix trace must equal one")
        eigenvalues = np.linalg.eigvalsh(self.matrix)
        if np.min(eigenvalues) < -1e-10:
            raise ValueError("density matrix must be positive semidefinite")
