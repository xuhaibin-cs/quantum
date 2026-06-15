# MiniQuantum Lab

MiniQuantum Lab is a progressive quantum-computing research environment built with Python and NumPy. It implements state vectors, density matrices, quantum noise, foundational algorithms, and MPS tensor networks from first principles, with browser-based visualizations of each computation stage.

It is not a replacement for Qiskit, Cirq, or real quantum hardware. Its purpose is to make the mathematics and implementation inspectable before introducing mature frameworks and hardware backends.

![MiniQuantum Lab visualizer](docs/screenshots/quantum-lab.png)

![MPS tensor-network lab](docs/screenshots/tensor-network-lab.png)

## Capabilities

- Pure-state state-vector engine for 1–20 qubits
- Single-qubit gates: `I`, `X`, `Y`, `Z`, `H`, `S`, and `T`
- Parameterized rotations: `RX(θ)`, `RY(θ)`, and `RZ(θ)`
- Controlled gates: `CNOT`, `CZ`, and `CP`, plus `SWAP`
- Born-rule measurement sampling
- Partial measurement, state collapse, and forced-branch experiments
- Reduced density matrices, Bloch vectors, purity, and Von Neumann entanglement entropy
- Density-matrix simulation and Kraus noise channels
- Bit flip, phase flip, depolarizing, amplitude damping, and phase damping
- Deutsch-Jozsa, Bernstein-Vazirani, Grover, QFT, and quantum teleportation
- MPS tensor networks, adjacent two-qubit gates, SVD truncation, and bond dimensions
- Runtime, memory, and fidelity benchmarks for state-vector and MPS simulation
- Full state snapshots after every gate operation
- A six-stage curriculum across five interactive workbenches

## Quick Start

Python 3.10 or newer is recommended:

```bash
cd Quantum
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m visualizer.server
```

Open:

```text
http://127.0.0.1:8768
```

To use another port:

```bash
python -m visualizer.server --port 9000
```

## Tests

```bash
python -m pytest -q
```

## Project Structure

```text
Quantum/
├── miniquantum/
│   ├── gates.py          # Quantum-gate matrices
│   ├── simulator.py      # State vectors, measurement, and reduced states
│   ├── density.py        # Mixed-state density matrices
│   ├── noise.py          # Kraus noise channels
│   ├── algorithms.py     # Foundational quantum algorithms
│   ├── mps.py            # MPS simulation and benchmarks
│   ├── curriculum.py     # Six-stage research curriculum
│   ├── circuit.py        # Circuits and step snapshots
│   └── experiments.py    # Built-in experiments
├── docs/
│   └── STUDY_GUIDE.md    # Stage-by-stage research guide
├── visualizer/
│   ├── server.py         # Framework-free HTTP and JSON API
│   └── static/           # HTML, CSS, Canvas, and SVG interface
└── tests/
```

## Mathematical Model

For `n` qubits, a pure state is a complex vector of length `2^n`:

$$
|\psi\rangle = \sum_{x=0}^{2^n-1} \alpha_x |x\rangle,
\qquad
\sum_x |\alpha_x|^2 = 1.
$$

A single-qubit gate is a `2 × 2` unitary matrix. The simulator groups amplitudes by the target bit and evaluates:

```math
\begin{bmatrix}
\alpha'_0 \\
\alpha'_1
\end{bmatrix}
=
U
\begin{bmatrix}
\alpha_0 \\
\alpha_1
\end{bmatrix}.
```

The probability of measuring computational basis state `|x>` follows the Born rule:

$$
P(x) = |\alpha_x|^2.
$$

For one qubit inside an entangled state, the project computes a reduced density matrix:

$$
\rho_q = \mathrm{Tr}_{\text{other qubits}}(|\psi\rangle\langle\psi|).
$$

Pauli expectation values produce its Bloch vector. In a Bell state, each individual qubit has zero Bloch vector and purity `0.5`, while the full two-qubit system remains pure.

## Learning Sequence

The complete workflow is documented in [STUDY_GUIDE.md](docs/STUDY_GUIDE.md):

1. Quantum states, phase, gates, and the Bloch sphere
2. Multiple qubits, Bell/GHZ states, and entanglement entropy
3. Partial measurement, collapse, density matrices, and teleportation
4. Kraus noise channels and foundational quantum algorithms
5. MPS, Schmidt decomposition, SVD truncation, and bond dimension
6. Accuracy, runtime, and memory research for state vectors and MPS

## Future Engineering Work

- General controlled and arbitrary matrix gates
- Parameterized circuits and variational quantum algorithms
- Qiskit and Cirq import/export
- Non-adjacent MPS gates with automatic SWAP routing
- Systematic random-circuit and entanglement-structure benchmarks
- An MLX backend for tensor contraction and SVD acceleration on Apple Silicon

## API

- `GET /api/catalog`: curriculum, experiments, algorithms, and noise channels
- `GET /api/experiments`: built-in circuit experiments
- `POST /api/simulate`: execute a circuit and return every state snapshot
- `POST /api/measure`: perform partial measurement and return pre/post-collapse states
- `POST /api/noise`: run a density-matrix noise experiment
- `POST /api/algorithm`: run a foundational quantum algorithm
- `POST /api/mps`: run the MPS-GHZ experiment
- `POST /api/benchmark`: compare state-vector and MPS simulation

Example:

```json
{
  "numQubits": 2,
  "shots": 1024,
  "operations": [
    {"gate": "H", "target": 0},
    {"gate": "CNOT", "control": 0, "target": 1}
  ]
}
```
