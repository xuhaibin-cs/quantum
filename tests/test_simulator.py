import math

import numpy as np
import pytest

from miniquantum import Circuit, GateOperation, QuantumState


def test_hadamard_creates_equal_superposition() -> None:
    state = QuantumState(1)
    state.apply("H", 0)

    np.testing.assert_allclose(state.probabilities(), [0.5, 0.5])
    np.testing.assert_allclose(state.bloch_vector(0), [1.0, 0.0, 0.0], atol=1e-12)


def test_phase_interference_becomes_bit_flip() -> None:
    state = QuantumState(1)
    state.apply("H", 0)
    state.apply("Z", 0)
    state.apply("H", 0)

    np.testing.assert_allclose(state.probabilities(), [0.0, 1.0], atol=1e-12)


def test_bell_state_is_entangled() -> None:
    circuit = Circuit(
        2,
        [
            GateOperation("H", target=0),
            GateOperation("CNOT", control=0, target=1),
        ],
    )
    result = circuit.run(shots=200, seed=3)
    final = result["steps"][-1]

    probabilities = [basis["probability"] for basis in final["states"]]
    np.testing.assert_allclose(probabilities, [0.5, 0.0, 0.0, 0.5])
    assert final["qubits"][0]["purity"] == pytest.approx(0.5)
    assert final["qubits"][1]["purity"] == pytest.approx(0.5)
    assert set(result["counts"]) <= {"00", "11"}


def test_ry_rotation_matches_expected_probability() -> None:
    state = QuantumState(1)
    state.apply("RY", 0, math.pi / 3)

    np.testing.assert_allclose(state.probabilities(), [0.75, 0.25], atol=1e-12)


def test_circuit_contains_initial_and_gate_snapshots() -> None:
    result = Circuit(1, [GateOperation("X", target=0)]).run(shots=10, seed=1)

    assert [step["label"] for step in result["steps"]] == ["Initial |0...0>", "X"]
    assert result["counts"] == {"1": 10}
