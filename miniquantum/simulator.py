from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .gates import matrix_for


@dataclass(frozen=True)
class MeasurementResult:
    counts: dict[str, int]
    shots: int


@dataclass(frozen=True)
class QubitMeasurement:
    qubit: int
    outcome: int
    probability: float


class QuantumState:
    """A compact state-vector simulator using q0 as the most significant bit."""

    def __init__(self, num_qubits: int) -> None:
        if not 1 <= num_qubits <= 20:
            raise ValueError("num_qubits must be between 1 and 20")
        self.num_qubits = num_qubits
        self.amplitudes = np.zeros(2**num_qubits, dtype=np.complex128)
        self.amplitudes[0] = 1

    def copy(self) -> "QuantumState":
        clone = QuantumState(self.num_qubits)
        clone.amplitudes = self.amplitudes.copy()
        return clone

    @classmethod
    def from_amplitudes(cls, amplitudes: np.ndarray) -> "QuantumState":
        values = np.asarray(amplitudes, dtype=np.complex128).reshape(-1)
        num_qubits = int(round(math.log2(len(values))))
        if len(values) != 2**num_qubits:
            raise ValueError("amplitude count must be a power of two")
        norm = float(np.linalg.norm(values))
        if math.isclose(norm, 0.0):
            raise ValueError("quantum state cannot have zero norm")
        state = cls(num_qubits)
        state.amplitudes = values / norm
        return state

    def apply(self, gate: str, target: int, theta: float | None = None) -> None:
        self._check_qubit(target)
        matrix = matrix_for(gate, theta)
        stride = 2 ** (self.num_qubits - target - 1)
        block = stride * 2
        for start in range(0, len(self.amplitudes), block):
            for offset in range(stride):
                zero_index = start + offset
                one_index = zero_index + stride
                pair = np.array(
                    [self.amplitudes[zero_index], self.amplitudes[one_index]],
                    dtype=np.complex128,
                )
                updated = matrix @ pair
                self.amplitudes[zero_index] = updated[0]
                self.amplitudes[one_index] = updated[1]

    def apply_controlled(self, gate: str, control: int, target: int) -> None:
        self._check_pair(control, target)
        matrix = matrix_for(gate)
        control_mask = 1 << (self.num_qubits - control - 1)
        target_mask = 1 << (self.num_qubits - target - 1)
        for index in range(len(self.amplitudes)):
            if not index & control_mask or index & target_mask:
                continue
            paired = index | target_mask
            zero_amp = self.amplitudes[index]
            one_amp = self.amplitudes[paired]
            self.amplitudes[index] = matrix[0, 0] * zero_amp + matrix[0, 1] * one_amp
            self.amplitudes[paired] = matrix[1, 0] * zero_amp + matrix[1, 1] * one_amp

    def apply_controlled_matrix(
        self,
        matrix: np.ndarray,
        control: int,
        target: int,
    ) -> None:
        self._check_pair(control, target)
        matrix = np.asarray(matrix, dtype=np.complex128)
        if matrix.shape != (2, 2):
            raise ValueError("controlled gate matrix must have shape (2, 2)")
        control_mask = 1 << (self.num_qubits - control - 1)
        target_mask = 1 << (self.num_qubits - target - 1)
        for index in range(len(self.amplitudes)):
            if not index & control_mask or index & target_mask:
                continue
            paired = index | target_mask
            pair = matrix @ self.amplitudes[[index, paired]]
            self.amplitudes[index], self.amplitudes[paired] = pair

    def swap(self, first: int, second: int) -> None:
        self._check_pair(first, second)
        first_mask = 1 << (self.num_qubits - first - 1)
        second_mask = 1 << (self.num_qubits - second - 1)
        for index in range(len(self.amplitudes)):
            first_bit = bool(index & first_mask)
            second_bit = bool(index & second_mask)
            if first_bit or not second_bit:
                continue
            paired = index ^ first_mask ^ second_mask
            self.amplitudes[index], self.amplitudes[paired] = (
                self.amplitudes[paired],
                self.amplitudes[index],
            )

    def probabilities(self) -> np.ndarray:
        return np.abs(self.amplitudes) ** 2

    def measure(self, shots: int = 1024, seed: int | None = None) -> MeasurementResult:
        if not 1 <= shots <= 100_000:
            raise ValueError("shots must be between 1 and 100000")
        rng = np.random.default_rng(seed)
        samples = rng.choice(len(self.amplitudes), size=shots, p=self.probabilities())
        labels, values = np.unique(samples, return_counts=True)
        counts = {
            format(int(label), f"0{self.num_qubits}b"): int(value)
            for label, value in zip(labels, values)
        }
        return MeasurementResult(counts=counts, shots=shots)

    def measure_qubit(
        self,
        qubit: int,
        seed: int | None = None,
        forced_outcome: int | None = None,
    ) -> QubitMeasurement:
        self._check_qubit(qubit)
        mask = 1 << (self.num_qubits - qubit - 1)
        probability_one = float(
            np.sum(
                [
                    probability
                    for index, probability in enumerate(self.probabilities())
                    if index & mask
                ]
            )
        )
        probabilities = np.array([1.0 - probability_one, probability_one])
        if forced_outcome is None:
            outcome = int(np.random.default_rng(seed).choice(2, p=probabilities))
        else:
            outcome = int(forced_outcome)
            if outcome not in (0, 1):
                raise ValueError("forced_outcome must be 0 or 1")
        probability = float(probabilities[outcome])
        if math.isclose(probability, 0.0, abs_tol=1e-15):
            raise ValueError(f"measurement outcome {outcome} has zero probability")
        for index in range(len(self.amplitudes)):
            bit = 1 if index & mask else 0
            if bit != outcome:
                self.amplitudes[index] = 0
        self.amplitudes /= math.sqrt(probability)
        return QubitMeasurement(qubit=qubit, outcome=outcome, probability=probability)

    def bloch_vector(self, qubit: int) -> tuple[float, float, float]:
        self._check_qubit(qubit)
        rho = self.reduced_density_matrix(qubit)
        x = 2 * float(np.real(rho[0, 1]))
        y = -2 * float(np.imag(rho[0, 1]))
        z = float(np.real(rho[0, 0] - rho[1, 1]))
        return self._clean(x), self._clean(y), self._clean(z)

    def reduced_density_matrix(self, qubit: int) -> np.ndarray:
        self._check_qubit(qubit)
        tensor = self.amplitudes.reshape([2] * self.num_qubits)
        moved = np.moveaxis(tensor, qubit, 0).reshape(2, -1)
        return moved @ moved.conj().T

    def purity(self, qubit: int) -> float:
        rho = self.reduced_density_matrix(qubit)
        return self._clean(float(np.real(np.trace(rho @ rho))))

    def qubit_entropy(self, qubit: int) -> float:
        eigenvalues = np.linalg.eigvalsh(self.reduced_density_matrix(qubit))
        positive = eigenvalues[eigenvalues > 1e-15]
        return self._clean(float(-np.sum(positive * np.log2(positive))))

    def bipartite_entropy(self, cut: int) -> float:
        if not 1 <= cut < self.num_qubits:
            raise ValueError("cut must split the qubit register")
        matrix = self.amplitudes.reshape(2**cut, 2 ** (self.num_qubits - cut))
        singular_values = np.linalg.svd(matrix, compute_uv=False)
        probabilities = singular_values**2
        positive = probabilities[probabilities > 1e-15]
        return self._clean(float(-np.sum(positive * np.log2(positive))))

    def as_dict(self) -> dict[str, object]:
        probabilities = self.probabilities()
        states = []
        for index, amplitude in enumerate(self.amplitudes):
            states.append(
                {
                    "basis": format(index, f"0{self.num_qubits}b"),
                    "real": self._clean(float(amplitude.real)),
                    "imag": self._clean(float(amplitude.imag)),
                    "magnitude": self._clean(float(abs(amplitude))),
                    "phase": self._clean(float(np.angle(amplitude))),
                    "probability": self._clean(float(probabilities[index])),
                }
            )
        qubits = []
        for qubit in range(self.num_qubits):
            x, y, z = self.bloch_vector(qubit)
            qubits.append(
                {
                    "index": qubit,
                    "bloch": {"x": x, "y": y, "z": z},
                    "purity": self.purity(qubit),
                    "entropy": self.qubit_entropy(qubit),
                }
            )
        entanglement = [
            {"cut": cut, "entropy": self.bipartite_entropy(cut)}
            for cut in range(1, self.num_qubits)
        ]
        return {"states": states, "qubits": qubits, "entanglement": entanglement}

    def _check_qubit(self, qubit: int) -> None:
        if not 0 <= qubit < self.num_qubits:
            raise ValueError(f"qubit {qubit} is outside 0..{self.num_qubits - 1}")

    def _check_pair(self, control: int, target: int) -> None:
        self._check_qubit(control)
        self._check_qubit(target)
        if control == target:
            raise ValueError("control and target must be different")

    @staticmethod
    def _clean(value: float) -> float:
        return 0.0 if math.isclose(value, 0.0, abs_tol=1e-12) else value
