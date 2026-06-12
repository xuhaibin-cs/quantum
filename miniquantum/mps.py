from __future__ import annotations

import math
import time
from typing import Any

import numpy as np

from .gates import matrix_for
from .simulator import QuantumState


CNOT = np.array(
    [
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
        [0, 0, 1, 0],
    ],
    dtype=np.complex128,
)
CZ = np.diag([1, 1, 1, -1]).astype(np.complex128)
SWAP = np.array(
    [
        [1, 0, 0, 0],
        [0, 0, 1, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
    ],
    dtype=np.complex128,
)


class MatrixProductState:
    """Open-boundary MPS with explicit SVD truncation for adjacent gates."""

    def __init__(self, num_qubits: int) -> None:
        if not 1 <= num_qubits <= 64:
            raise ValueError("num_qubits must be between 1 and 64")
        self.num_qubits = num_qubits
        self.tensors = []
        for _ in range(num_qubits):
            tensor = np.zeros((1, 2, 1), dtype=np.complex128)
            tensor[0, 0, 0] = 1
            self.tensors.append(tensor)
        self.discarded_weight = 0.0

    def apply(self, gate: str, target: int, theta: float | None = None) -> None:
        self._check_qubit(target)
        matrix = matrix_for(gate, theta)
        self.tensors[target] = np.einsum(
            "ab,lbr->lar",
            matrix,
            self.tensors[target],
            optimize=True,
        )

    def apply_two_qubit(
        self,
        matrix: np.ndarray,
        first: int,
        second: int,
        max_bond: int | None = None,
        cutoff: float = 0.0,
    ) -> dict[str, Any]:
        self._check_qubit(first)
        self._check_qubit(second)
        if second != first + 1:
            raise ValueError("MPS two-qubit gates currently require adjacent qubits")
        left = self.tensors[first]
        right = self.tensors[second]
        combined = np.einsum("lam,mbr->labr", left, right, optimize=True)
        gate = np.asarray(matrix, dtype=np.complex128).reshape(2, 2, 2, 2)
        updated = np.einsum("abcd,lcdr->labr", gate, combined, optimize=True)
        left_dim, _, _, right_dim = updated.shape
        flattened = updated.reshape(left_dim * 2, 2 * right_dim)
        u, singular, vh = np.linalg.svd(flattened, full_matrices=False)
        keep = len(singular)
        if cutoff > 0:
            above_cutoff = int(np.sum(singular > cutoff))
            keep = max(1, above_cutoff)
        if max_bond is not None:
            keep = min(keep, max(1, max_bond))
        discarded = float(np.sum(singular[keep:] ** 2))
        self.discarded_weight += discarded
        u = u[:, :keep]
        singular = singular[:keep]
        vh = vh[:keep]
        self.tensors[first] = u.reshape(left_dim, 2, keep)
        self.tensors[second] = (singular[:, None] * vh).reshape(keep, 2, right_dim)
        self._renormalize()
        return {
            "bond": first,
            "kept": keep,
            "discardedWeight": discarded,
            "singularValues": [float(value) for value in singular],
        }

    def apply_cnot(
        self,
        control: int,
        target: int,
        max_bond: int | None = None,
        cutoff: float = 0.0,
    ) -> dict[str, Any]:
        if target != control + 1:
            raise ValueError("CNOT currently expects target = control + 1")
        return self.apply_two_qubit(CNOT, control, target, max_bond, cutoff)

    def to_statevector(self) -> np.ndarray:
        combined = self.tensors[0]
        for tensor in self.tensors[1:]:
            combined = np.tensordot(combined, tensor, axes=([-1], [0]))
        return combined.reshape(-1)

    def probabilities(self) -> np.ndarray:
        return np.abs(self.to_statevector()) ** 2

    def bond_dimensions(self) -> list[int]:
        return [int(tensor.shape[2]) for tensor in self.tensors[:-1]]

    def memory_bytes(self) -> int:
        return sum(tensor.nbytes for tensor in self.tensors)

    def as_dict(self, include_state: bool = True) -> dict[str, Any]:
        result: dict[str, Any] = {
            "numQubits": self.num_qubits,
            "bondDimensions": self.bond_dimensions(),
            "maxBondDimension": max(self.bond_dimensions(), default=1),
            "discardedWeight": self.discarded_weight,
            "memoryBytes": self.memory_bytes(),
            "tensorShapes": [list(tensor.shape) for tensor in self.tensors],
        }
        if include_state and self.num_qubits <= 12:
            vector = self.to_statevector()
            result["states"] = [
                {
                    "basis": format(index, f"0{self.num_qubits}b"),
                    "real": float(value.real),
                    "imag": float(value.imag),
                    "probability": float(abs(value) ** 2),
                }
                for index, value in enumerate(vector)
                if abs(value) > 1e-12
            ]
        return result

    def _renormalize(self) -> None:
        environment = np.ones((1, 1), dtype=np.complex128)
        for tensor in self.tensors:
            environment = np.einsum(
                "ab,asr,bst->rt",
                environment,
                tensor,
                tensor.conj(),
                optimize=True,
            )
        norm_squared = float(np.real(environment[0, 0]))
        if math.isclose(norm_squared, 0.0):
            raise ValueError("MPS norm vanished")
        self.tensors[-1] /= math.sqrt(norm_squared)

    def _check_qubit(self, qubit: int) -> None:
        if not 0 <= qubit < self.num_qubits:
            raise ValueError(f"qubit {qubit} is outside 0..{self.num_qubits - 1}")


def ghz_mps(
    num_qubits: int,
    max_bond: int | None = None,
    cutoff: float = 0.0,
) -> tuple[MatrixProductState, list[dict[str, Any]]]:
    mps = MatrixProductState(num_qubits)
    mps.apply("H", 0)
    decompositions = []
    for qubit in range(num_qubits - 1):
        decompositions.append(
            mps.apply_cnot(
                qubit,
                qubit + 1,
                max_bond=max_bond,
                cutoff=cutoff,
            )
        )
    return mps, decompositions


def mps_experiment(
    num_qubits: int = 8,
    max_bond: int = 16,
    cutoff: float = 1e-12,
) -> dict[str, Any]:
    if not 2 <= num_qubits <= 16:
        raise ValueError("MPS experiment supports 2..16 qubits")
    mps, decompositions = ghz_mps(num_qubits, max_bond=max_bond, cutoff=cutoff)
    result = mps.as_dict(include_state=num_qubits <= 10)
    result["decompositions"] = decompositions
    result["stateVectorMemoryBytes"] = 2**num_qubits * np.dtype(np.complex128).itemsize
    if num_qubits <= 16:
        exact = np.zeros(2**num_qubits, dtype=np.complex128)
        exact[0] = exact[-1] = 1 / math.sqrt(2)
        vector = mps.to_statevector()
        result["fidelity"] = float(abs(np.vdot(exact, vector)) ** 2)
    return result


def benchmark_simulators(
    max_qubits: int = 12,
    max_bond: int = 16,
) -> dict[str, Any]:
    if not 2 <= max_qubits <= 16:
        raise ValueError("max_qubits must be between 2 and 16")
    rows = []
    for num_qubits in range(2, max_qubits + 1):
        state_start = time.perf_counter()
        state = QuantumState(num_qubits)
        state.apply("H", 0)
        for qubit in range(num_qubits - 1):
            state.apply_controlled("X", qubit, qubit + 1)
        state_seconds = time.perf_counter() - state_start

        mps_start = time.perf_counter()
        mps, _ = ghz_mps(num_qubits, max_bond=max_bond)
        mps_seconds = time.perf_counter() - mps_start
        mps_vector = mps.to_statevector()
        fidelity = float(abs(np.vdot(state.amplitudes, mps_vector)) ** 2)
        rows.append(
            {
                "numQubits": num_qubits,
                "stateVectorSeconds": state_seconds,
                "mpsSeconds": mps_seconds,
                "stateVectorBytes": state.amplitudes.nbytes,
                "mpsBytes": mps.memory_bytes(),
                "maxBondDimension": max(mps.bond_dimensions(), default=1),
                "fidelity": fidelity,
            }
        )
    return {
        "workload": "GHZ nearest-neighbor circuit",
        "maxBond": max_bond,
        "rows": rows,
    }
