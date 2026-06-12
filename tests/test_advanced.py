import math

import numpy as np
import pytest

from miniquantum import DensityMatrix, QuantumState
from miniquantum.algorithms import run_algorithm, teleportation_experiment
from miniquantum.mps import benchmark_simulators, ghz_mps
from miniquantum.noise import kraus_operators, noise_experiment


def test_partial_measurement_collapses_bell_state() -> None:
    state = QuantumState(2)
    state.apply("H", 0)
    state.apply_controlled("X", 0, 1)

    result = state.measure_qubit(0, forced_outcome=1)

    assert result.probability == pytest.approx(0.5)
    np.testing.assert_allclose(state.probabilities(), [0, 0, 0, 1])


def test_bell_entanglement_entropy_is_one() -> None:
    state = QuantumState(2)
    state.apply("H", 0)
    state.apply_controlled("X", 0, 1)

    assert state.bipartite_entropy(1) == pytest.approx(1.0)
    assert state.qubit_entropy(0) == pytest.approx(1.0)


def test_phase_damping_removes_coherence() -> None:
    state = QuantumState(1)
    state.apply("H", 0)
    density = DensityMatrix.from_state(state)
    density.apply_channel(kraus_operators("phase_damping", 1.0), 0)

    np.testing.assert_allclose(density.matrix, np.diag([0.5, 0.5]), atol=1e-12)
    assert density.purity() == pytest.approx(0.5)


def test_amplitude_damping_relaxes_one_to_zero() -> None:
    result = noise_experiment("amplitude_damping", 1.0, preparation="one")

    assert result["after"]["probabilities"] == pytest.approx([1.0, 0.0])
    assert result["fidelity"] == pytest.approx(0.0)


def test_grover_amplifies_marked_state() -> None:
    result = run_algorithm("grover", shots=100, seed=2)["result"]
    probabilities = [entry["probability"] for entry in result["steps"][-1]["states"]]

    np.testing.assert_allclose(probabilities, [0, 0, 0, 1], atol=1e-12)
    assert result["counts"] == {"11": 100}


def test_qft_has_uniform_probabilities() -> None:
    result = run_algorithm("qft", variant="101", shots=80, seed=2)["result"]
    probabilities = [entry["probability"] for entry in result["steps"][-1]["states"]]

    np.testing.assert_allclose(probabilities, np.full(8, 1 / 8), atol=1e-12)


def test_teleportation_all_branches_recover_message() -> None:
    result = teleportation_experiment(theta=math.pi / 2, phi=math.pi / 5)

    assert sum(branch["probability"] for branch in result["branches"]) == pytest.approx(1.0)
    for branch in result["branches"]:
        assert branch["probability"] == pytest.approx(0.25)
        assert branch["fidelity"] == pytest.approx(1.0)


def test_mps_matches_exact_ghz_state() -> None:
    mps, _ = ghz_mps(6, max_bond=4)
    expected = np.zeros(64, dtype=np.complex128)
    expected[0] = expected[-1] = 1 / math.sqrt(2)

    np.testing.assert_allclose(mps.to_statevector(), expected, atol=1e-12)
    assert max(mps.bond_dimensions()) == 2


def test_benchmark_reports_exact_fidelity() -> None:
    benchmark = benchmark_simulators(max_qubits=4, max_bond=4)

    assert len(benchmark["rows"]) == 3
    assert all(row["fidelity"] == pytest.approx(1.0) for row in benchmark["rows"])
