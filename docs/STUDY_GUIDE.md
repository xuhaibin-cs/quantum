# MiniQuantum Progressive Research Guide

This guide connects every mathematical concept to executable code and visualization. Work through the stages in order because each stage uses the previous implementation as a verifiable baseline.

## Setup

```bash
cd Quantum
source .venv/bin/activate
python -m visualizer.server
```

Open `http://127.0.0.1:8768` and follow the stage navigation. Keep the source and tests nearby:

```bash
python -m pytest -q
```

## Stage 1: Quantum-State Foundations

### Core Questions

- Why are complex amplitudes different from probabilities?
- How do global phase and relative phase differ?
- How does a `2 × 2` unitary rotate a Bloch vector?
- Why does `H → Z → H` transform `|0>` into `|1>`?

### Experiments

1. Select `Single-qubit superposition` and compare amplitude `1/sqrt(2)` with probability `1/2`.
2. Step through `Phase interference` and record probabilities and phases at every stage.
3. Select `Bloch-sphere rotation` and inspect the effects of `RY` and `RZ`.
4. Build custom `X/H/Z/RX/RY/RZ` circuits.

### Source

- `miniquantum/gates.py`
- `QuantumState.apply`
- `QuantumState.probabilities`
- `QuantumState.bloch_vector`

### Completion Test

Derive a single-qubit circuit's final amplitudes, probabilities, and Bloch vector by hand.

## Stage 2: Multiple Qubits and Entanglement

### Core Questions

- Why does the tensor product create a `2^n`-dimensional state space?
- Why can a Bell state not be factored into two single-qubit states?
- Why is global purity 1 while local purity is 0.5?
- How are entanglement entropy and Schmidt coefficients related?

### Experiments

1. Execute the Bell experiment and record all amplitudes after H and CNOT.
2. Compare each qubit's Bloch vector, purity, and entropy.
3. Execute GHZ and verify that only `|000>` and `|111>` are nonzero.
4. Compare Bell and GHZ entanglement across different bipartitions.

### Source

- `QuantumState.reduced_density_matrix`
- `QuantumState.qubit_entropy`
- `QuantumState.bipartite_entropy`

### Completion Test

Explain why a globally pure state can have locally maximally mixed subsystems.

## Stage 3: Measurement and Mixed States

### Core Questions

- How does a single measurement differ from repeated sampling?
- Where do projection, normalization, and collapse occur?
- Why do classical probability mixtures require density matrices?
- Why does teleportation transfer no matter and permit no faster-than-light communication?

### Experiments

1. Measure q0 of a Bell state and force outcomes 0 and 1.
2. Inspect the correlated collapse of the other qubit.
3. Select `Quantum teleportation` in the algorithm workbench.
4. Compare branch probabilities, correction gates, and final fidelity.

### Source

- `QuantumState.measure_qubit`
- `miniquantum/density.py`
- `teleportation_experiment`

### Completion Test

Derive the Bell measurement branches and explain why classical correction is necessary.

## Stage 4: Noise and Quantum Algorithms

### Core Questions

- How do Kraus operators preserve complete positivity and trace?
- Why does decoherence reduce purity and fidelity?
- How do quantum algorithms convert hidden phase into measurable probability?

### Noise Experiments

1. Apply phase damping to `|+>` while increasing `p`.
2. Apply amplitude damping to `|1>` and observe the z component move toward `+1`.
3. Apply depolarizing noise to a Bell state and inspect purity and fidelity.
4. Compare the density-matrix magnitude plots before and after noise.

### Algorithm Experiments

1. Deutsch-Jozsa: compare constant and balanced oracles.
2. Bernstein-Vazirani: recover the hidden string `101`.
3. Grover: inspect oracle phase marking and diffusion.
4. QFT: verify uniform probability with a phase gradient in the amplitudes.
5. Teleportation: connect entanglement, measurement, and classical control.

### Source

- `miniquantum/noise.py`
- `miniquantum/algorithms.py`

### Completion Test

Identify where each algorithm writes phase information and where interference reads it out.

## Stage 5: MPS Tensor Networks

### Core Questions

- Why does a full state vector require `O(2^n)` memory?
- What does an MPS bond index represent?
- Why is SVD required after a two-qubit gate?
- How do bond dimension, entanglement entropy, and truncation error interact?

### Experiments

1. Run an eight-qubit GHZ experiment and observe bond dimension 2.
2. Set maximum bond dimension to 1 and compare fidelity with discarded weight.
3. Increase the qubit count and compare theoretical state-vector memory with actual MPS memory.
4. Inspect retained singular values after each SVD.

### Source

- `MatrixProductState.apply`
- `MatrixProductState.apply_two_qubit`
- `ghz_mps`

### Completion Test

Starting from a merged two-site tensor, derive the reshape, SVD, truncation, and split dimensions.

## Stage 6: Performance and Research

### Core Questions

- Is an MPS always faster than a state vector?
- Why does an entangled GHZ state require only bond dimension 2?
- Which circuits cause exponential bond-dimension growth?
- How should runtime, memory, accuracy, and truncation error be reported together?

### Experiments

1. Run the 2–12 qubit GHZ benchmark.
2. Compare exponential state-vector memory growth with near-linear MPS growth.
3. Notice that a NumPy state vector may be faster at small scales.
4. Extend `benchmark_simulators` with random adjacent-gate circuits and varying depth.
5. Record bond dimension, entropy, runtime, memory, and fidelity.

### Research Questions

- When does an MPS outperform a state vector for different entanglement structures?
- How does the optimal bond dimension scale with circuit depth at fixed error?
- Where is the CPU/GPU crossover for SVD and tensor contraction on Apple Silicon?
- Can online entanglement metrics select the simulation backend automatically?

### Experimental Discipline

- Fix random seeds, hardware, software versions, and thread counts.
- Distinguish peak memory, theoretical memory, and actual object storage.
- Report warm-up and steady-state runtime separately.
- Report fidelity or a verifiable error bound for every approximation.
- Cross-check results against the state-vector baseline and mature frameworks.
