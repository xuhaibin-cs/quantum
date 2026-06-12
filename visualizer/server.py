from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from miniquantum import Circuit, GateOperation
from miniquantum.algorithms import ALGORITHMS, run_algorithm
from miniquantum.curriculum import CURRICULUM
from miniquantum.experiments import EXPERIMENTS
from miniquantum.mps import benchmark_simulators, mps_experiment
from miniquantum.noise import NOISE_CHANNELS, noise_experiment


ROOT = Path(__file__).resolve().parent
STATIC_ROOT = ROOT / "static"
CONTENT_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}


class QuantumLabHandler(BaseHTTPRequestHandler):
    server_version = "MiniQuantumLab/0.1"

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/catalog":
            self._send_json(
                {
                    "curriculum": CURRICULUM,
                    "experiments": EXPERIMENTS,
                    "algorithms": ALGORITHMS,
                    "noiseChannels": NOISE_CHANNELS,
                }
            )
            return
        if path == "/api/experiments":
            self._send_json({"experiments": EXPERIMENTS})
            return
        if path == "/api/health":
            self._send_json({"status": "ok"})
            return
        self._serve_static(path)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            payload = self._read_json()
            if path == "/api/simulate":
                self._send_json(self._simulate(payload))
                return
            if path == "/api/measure":
                self._send_json(self._measure(payload))
                return
            if path == "/api/noise":
                self._send_json(
                    noise_experiment(
                        channel=str(payload.get("channel", "phase_damping")),
                        probability=float(payload.get("probability", 0.35)),
                        preparation=str(payload.get("preparation", "plus")),
                        target=int(payload.get("target", 0)),
                    )
                )
                return
            if path == "/api/algorithm":
                variant_value = payload.get("variant")
                self._send_json(
                    run_algorithm(
                        key=str(payload.get("key", "grover")),
                        variant=None if variant_value is None else str(variant_value),
                        shots=int(payload.get("shots", 1024)),
                        seed=int(payload.get("seed", 7)),
                    )
                )
                return
            if path == "/api/mps":
                self._send_json(
                    mps_experiment(
                        num_qubits=int(payload.get("numQubits", 8)),
                        max_bond=int(payload.get("maxBond", 16)),
                        cutoff=float(payload.get("cutoff", 1e-12)),
                    )
                )
                return
            if path == "/api/benchmark":
                self._send_json(
                    benchmark_simulators(
                        max_qubits=int(payload.get("maxQubits", 12)),
                        max_bond=int(payload.get("maxBond", 16)),
                    )
                )
                return
            self._send_json({"error": "Unknown API endpoint"}, status=404)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self._send_json({"error": str(exc)}, status=400)

    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[quantum-lab] {self.address_string()} - {fmt % args}")

    def _read_json(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length > 1_000_000:
            raise ValueError("Request body is too large")
        raw = self.rfile.read(content_length)
        value = json.loads(raw or b"{}")
        if not isinstance(value, dict):
            raise ValueError("JSON body must be an object")
        return value

    def _circuit_from_payload(self, payload: dict[str, Any]) -> Circuit:
        num_qubits = int(payload.get("numQubits", 1))
        raw_operations = payload.get("operations", [])
        if not isinstance(raw_operations, list):
            raise ValueError("operations must be a list")
        operations = [GateOperation.from_dict(item) for item in raw_operations]
        return Circuit(num_qubits, operations)

    def _simulate(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._circuit_from_payload(payload).run(
            shots=int(payload.get("shots", 1024)),
            seed=int(payload.get("seed", 7)),
        )

    def _measure(self, payload: dict[str, Any]) -> dict[str, Any]:
        state = self._circuit_from_payload(payload).evolve()
        before = state.as_dict()
        forced = payload.get("outcome")
        measurement = state.measure_qubit(
            qubit=int(payload.get("qubit", 0)),
            seed=int(payload.get("seed", 7)),
            forced_outcome=None if forced is None else int(forced),
        )
        return {
            "measurement": {
                "qubit": measurement.qubit,
                "outcome": measurement.outcome,
                "probability": measurement.probability,
            },
            "before": before,
            "after": state.as_dict(),
        }

    def _serve_static(self, path: str) -> None:
        relative = "index.html" if path in {"", "/"} else path.lstrip("/")
        candidate = (STATIC_ROOT / relative).resolve()
        if STATIC_ROOT.resolve() not in candidate.parents:
            self.send_error(403)
            return
        if not candidate.is_file():
            self.send_error(404)
            return
        data = candidate.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES.get(candidate.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, value: Any, status: int = 200) -> None:
        data = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the MiniQuantum browser lab.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8768, type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), QuantumLabHandler)
    print(f"MiniQuantum Lab: http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
