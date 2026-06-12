from __future__ import annotations

from typing import Any


CURRICULUM: list[dict[str, Any]] = [
    {
        "stage": 1,
        "key": "fundamentals",
        "name": "Quantum-State Foundations",
        "subtitle": "Amplitudes, phases, gates, and the Bloch sphere",
        "status": "implemented",
        "topics": ["Complex amplitudes and normalization", "Born rule", "Pauli and Hadamard gates", "Rotations and interference"],
        "experiments": ["superposition", "rotation", "interference"],
        "researchQuestion": "How does relative phase become measurable probability through interference?",
    },
    {
        "stage": 2,
        "key": "entanglement",
        "name": "Multiple Qubits and Entanglement",
        "subtitle": "Tensor products, Bell/GHZ states, and entanglement entropy",
        "status": "implemented",
        "topics": ["CNOT and CZ", "Reduced density matrices", "Purity", "Von Neumann entropy"],
        "experiments": ["bell", "ghz"],
        "researchQuestion": "How can a globally pure state contain locally mixed states?",
    },
    {
        "stage": 3,
        "key": "measurement",
        "name": "Measurement and Mixed States",
        "subtitle": "Collapse, branches, and classical control",
        "status": "implemented",
        "topics": ["Partial measurement", "State collapse", "Density matrices", "Quantum teleportation"],
        "experiments": ["teleportation"],
        "researchQuestion": "How can random measurement coexist with deterministic state transfer?",
    },
    {
        "stage": 4,
        "key": "noise_algorithms",
        "name": "Noise and Algorithms",
        "subtitle": "Kraus channels and quantum algorithm primitives",
        "status": "implemented",
        "topics": ["Decoherence", "Fidelity", "Deutsch-Jozsa", "Grover", "QFT"],
        "experiments": ["noise", "deutsch_jozsa", "bernstein_vazirani", "grover", "qft"],
        "researchQuestion": "How do circuit structure and noise jointly determine algorithm success?",
    },
    {
        "stage": 5,
        "key": "tensor_network",
        "name": "Tensor-Network Simulation",
        "subtitle": "MPS, SVD, and bond dimension",
        "status": "implemented",
        "topics": ["Matrix product states", "Schmidt decomposition", "SVD truncation", "Truncation error"],
        "experiments": ["mps_ghz"],
        "researchQuestion": "When does entanglement growth eliminate the compression advantage of an MPS?",
    },
    {
        "stage": 6,
        "key": "research",
        "name": "Performance and Research",
        "subtitle": "Accuracy, memory, runtime, and backend selection",
        "status": "implemented",
        "topics": ["State-vector baseline", "MPS benchmark", "Memory complexity", "GPU backend roadmap"],
        "experiments": ["benchmark"],
        "researchQuestion": "When should a given circuit use a state vector or an MPS?",
    },
]
