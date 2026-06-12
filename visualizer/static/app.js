const state = {
  experiments: {},
  curriculum: [],
  algorithms: {},
  noiseChannels: {},
  experimentKey: "bell",
  numQubits: 2,
  operations: [],
  result: null,
  step: 0,
  selectedGate: "H",
  blochQubit: 0,
  view: { yaw: -0.55, pitch: 0.35 },
  drag: null,
};

const gates = ["H", "X", "Y", "Z", "S", "T", "RX", "RY", "RZ", "CNOT", "CZ", "CP", "SWAP"];
const controlled = new Set(["CNOT", "CZ", "CP", "SWAP"]);
const rotations = new Set(["RX", "RY", "RZ", "CP"]);
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}

function setStatus(message, error = false) {
  $("status").textContent = message;
  $("status").classList.toggle("error", error);
}

function formatNumber(value, digits = 3) {
  const clean = Math.abs(value) < 1e-10 ? 0 : value;
  return clean.toFixed(digits);
}

function gateText(operation) {
  if (operation.theta != null) {
    const piRatio = operation.theta / Math.PI;
    return `${operation.gate}(${formatNumber(piRatio, 2)}π)`;
  }
  return operation.gate;
}

function populatePalette() {
  $("gatePalette").innerHTML = gates
    .map(
      (gate) =>
        `<button class="gate-button ${controlled.has(gate) ? "controlled" : ""}" data-gate="${gate}">${gate}</button>`,
    )
    .join("");
  document.querySelectorAll(".gate-button").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedGate = button.dataset.gate;
      updateGateOptions();
      addSelectedGate();
    });
  });
}

function populateQubitOptions() {
  const options = Array.from(
    { length: state.numQubits },
    (_, index) => `<option value="${index}">q${index}</option>`,
  ).join("");
  $("targetQubit").innerHTML = options;
  $("controlQubit").innerHTML = options;
  $("blochQubit").innerHTML = options;
  if (state.numQubits > 1) $("targetQubit").value = "1";
  state.blochQubit = Math.min(state.blochQubit, state.numQubits - 1);
  $("blochQubit").value = String(state.blochQubit);
  updateGateOptions();
}

function updateGateOptions() {
  document.querySelectorAll(".gate-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.gate === state.selectedGate);
  });
  $("controlField").classList.toggle("hidden", !controlled.has(state.selectedGate));
  $("thetaField").classList.toggle("hidden", !rotations.has(state.selectedGate));
}

function addSelectedGate() {
  const target = Number($("targetQubit").value);
  const operation = { gate: state.selectedGate, target };
  if (controlled.has(state.selectedGate)) {
    if (state.numQubits < 2) {
      setStatus(`${state.selectedGate} requires at least two qubits.`, true);
      return;
    }
    operation.control = Number($("controlQubit").value);
    if (operation.control === operation.target) {
      operation.target = (operation.control + 1) % state.numQubits;
    }
  }
  if (rotations.has(state.selectedGate)) operation.theta = Number($("thetaValue").value);
  state.operations.push(operation);
  renderOperationList();
  runCircuit();
}

function renderOperationList() {
  if (!state.operations.length) {
    $("operationList").innerHTML =
      '<div class="operation-empty">Choose a quantum gate above to build a circuit.<br />Every operation preserves a state snapshot.</div>';
    return;
  }
  $("operationList").innerHTML = state.operations
    .map((operation, index) => {
      const qubits =
        operation.control == null
          ? `target q${operation.target}`
          : `q${operation.control} → q${operation.target}`;
      return `<div class="operation">
        <span class="operation-index">${String(index + 1).padStart(2, "0")}</span>
        <div><strong>${gateText(operation)}</strong><small>${qubits}</small></div>
        <button class="delete-operation" data-index="${index}" aria-label="Delete">×</button>
      </div>`;
    })
    .join("");
  document.querySelectorAll(".delete-operation").forEach((button) => {
    button.addEventListener("click", () => {
      state.operations.splice(Number(button.dataset.index), 1);
      renderOperationList();
      runCircuit();
    });
  });
}

async function runCircuit() {
  const runButton = $("runBtn");
  runButton.disabled = true;
  setStatus("Computing the state vector and measurement distribution...");
  try {
    state.result = await api("/api/simulate", {
      method: "POST",
      body: JSON.stringify({
        numQubits: state.numQubits,
        operations: state.operations,
        shots: Number($("shots").value),
        seed: 7,
      }),
    });
    state.step = state.result.steps.length - 1;
    renderAll();
    setStatus(`Complete: ${state.operations.length} quantum gates and ${state.result.shots} shots.`);
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    runButton.disabled = false;
  }
}

function loadExperiment(key) {
  const experiment = state.experiments[key];
  if (!experiment) return;
  state.experimentKey = key;
  state.numQubits = experiment.numQubits;
  state.operations = experiment.operations.map((operation) => ({ ...operation }));
  $("qubitCount").value = String(state.numQubits);
  populateQubitOptions();
  renderOperationList();
  renderConcept();
  runCircuit();
}

function currentStep() {
  return state.result?.steps[state.step];
}

function renderAll() {
  if (!state.result) return;
  $("stepSlider").max = String(state.result.steps.length - 1);
  $("stepSlider").value = String(state.step);
  $("stepLabel").textContent = `${state.step} / ${state.result.steps.length - 1}`;
  $("prevStep").disabled = state.step === 0;
  $("nextStep").disabled = state.step === state.result.steps.length - 1;
  const step = currentStep();
  $("stepDescription").textContent =
    step.operation == null
      ? "Initial state: every qubit starts in |0⟩."
      : `Step ${state.step} applies ${gateText(step.operation)} to q${step.operation.target}${
          step.operation.control == null ? "" : `, controlled by q${step.operation.control}`
        }。`;
  renderMetrics(step);
  renderCircuit();
  renderBloch();
  renderProbabilities(step.states);
  renderState(step.states);
  renderMeasurements();
}

function renderMetrics(step) {
  const nonzero = step.states.filter((item) => item.probability > 1e-10).length;
  const purity = step.qubits.reduce((sum, qubit) => sum + qubit.purity, 0) / step.qubits.length;
  $("headerMetrics").innerHTML = `
    <div class="header-metric"><span>Qubits</span><strong>${state.numQubits}</strong></div>
    <div class="header-metric"><span>State dim</span><strong>${2 ** state.numQubits}</strong></div>
    <div class="header-metric"><span>Active basis</span><strong>${nonzero}</strong></div>
    <div class="header-metric"><span>Avg purity</span><strong>${formatNumber(purity)}</strong></div>`;
}

function renderCircuit() {
  const svg = $("circuitSvg");
  const width = Math.max(520, 110 + state.operations.length * 76);
  const height = Math.max(120, 42 + state.numQubits * 48);
  const yFor = (qubit) => 38 + qubit * 48;
  const pieces = [];
  for (let qubit = 0; qubit < state.numQubits; qubit += 1) {
    const y = yFor(qubit);
    pieces.push(`<text x="8" y="${y + 4}" fill="#8c9aaf" font-size="11" font-family="monospace">q${qubit} |0⟩</text>`);
    pieces.push(`<line x1="66" y1="${y}" x2="${width - 18}" y2="${y}" stroke="#3b4b65" stroke-width="1"/>`);
  }
  state.operations.forEach((operation, index) => {
    const x = 105 + index * 76;
    const active = index + 1 === state.step;
    const passed = index + 1 <= state.step;
    const stroke = active ? "#ffbe5c" : passed ? "#55d8ff" : "#3b4b65";
    const fill = active ? "rgba(255,190,92,.16)" : passed ? "rgba(85,216,255,.12)" : "#10151f";
    if (operation.control != null) {
      const controlY = yFor(operation.control);
      const targetY = yFor(operation.target);
      pieces.push(`<line x1="${x}" y1="${controlY}" x2="${x}" y2="${targetY}" stroke="${stroke}" stroke-width="2"/>`);
      pieces.push(`<circle cx="${x}" cy="${controlY}" r="5" fill="${stroke}"/>`);
      pieces.push(`<circle cx="${x}" cy="${targetY}" r="15" fill="${fill}" stroke="${stroke}" stroke-width="2"/>`);
      pieces.push(`<line x1="${x - 9}" y1="${targetY}" x2="${x + 9}" y2="${targetY}" stroke="${stroke}"/>`);
      pieces.push(`<line x1="${x}" y1="${targetY - 9}" x2="${x}" y2="${targetY + 9}" stroke="${stroke}"/>`);
    } else {
      const y = yFor(operation.target);
      pieces.push(`<rect x="${x - 19}" y="${y - 17}" width="38" height="34" rx="5" fill="${fill}" stroke="${stroke}" stroke-width="1.5"/>`);
      pieces.push(`<text x="${x}" y="${y + 4}" text-anchor="middle" fill="${stroke}" font-size="11" font-weight="700" font-family="monospace">${operation.gate}</text>`);
    }
    pieces.push(`<text x="${x}" y="${height - 7}" text-anchor="middle" fill="#657289" font-size="9" font-family="monospace">${index + 1}</text>`);
  });
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = pieces.join("");
}

function rotatePoint(point) {
  const { yaw, pitch } = state.view;
  const cy = Math.cos(yaw);
  const sy = Math.sin(yaw);
  const cp = Math.cos(pitch);
  const sp = Math.sin(pitch);
  const x1 = point.x * cy + point.z * sy;
  const z1 = -point.x * sy + point.z * cy;
  return { x: x1, y: point.y * cp - z1 * sp, z: point.y * sp + z1 * cp };
}

function renderBloch() {
  const canvas = $("blochCanvas");
  const ctx = canvas.getContext("2d");
  const ratio = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = Math.max(1, rect.width * ratio);
  canvas.height = Math.max(1, rect.height * ratio);
  ctx.scale(ratio, ratio);
  const width = rect.width;
  const height = rect.height;
  const cx = width / 2;
  const cy = height / 2 + 4;
  const radius = Math.min(width, height) * 0.34;
  ctx.clearRect(0, 0, width, height);

  const project = (point) => {
    const rotated = rotatePoint(point);
    return { x: cx + rotated.x * radius, y: cy - rotated.y * radius, z: rotated.z };
  };
  ctx.lineWidth = 1;
  ctx.strokeStyle = "rgba(140,154,175,.23)";
  for (let latitude = -60; latitude <= 60; latitude += 30) {
    ctx.beginPath();
    for (let degree = 0; degree <= 360; degree += 4) {
      const phi = (degree * Math.PI) / 180;
      const theta = (latitude * Math.PI) / 180;
      const point = project({
        x: Math.cos(theta) * Math.cos(phi),
        y: Math.sin(theta),
        z: Math.cos(theta) * Math.sin(phi),
      });
      if (degree === 0) ctx.moveTo(point.x, point.y);
      else ctx.lineTo(point.x, point.y);
    }
    ctx.stroke();
  }
  for (let longitude = 0; longitude < 180; longitude += 30) {
    ctx.beginPath();
    for (let degree = -90; degree <= 90; degree += 4) {
      const theta = (degree * Math.PI) / 180;
      const phi = (longitude * Math.PI) / 180;
      const point = project({
        x: Math.cos(theta) * Math.cos(phi),
        y: Math.sin(theta),
        z: Math.cos(theta) * Math.sin(phi),
      });
      if (degree === -90) ctx.moveTo(point.x, point.y);
      else ctx.lineTo(point.x, point.y);
    }
    ctx.stroke();
  }

  const axes = [
    [{ x: -1.15, y: 0, z: 0 }, { x: 1.15, y: 0, z: 0 }, "X"],
    [{ x: 0, y: -1.15, z: 0 }, { x: 0, y: 1.15, z: 0 }, "Z"],
    [{ x: 0, y: 0, z: -1.15 }, { x: 0, y: 0, z: 1.15 }, "Y"],
  ];
  axes.forEach(([start, end, label]) => {
    const a = project(start);
    const b = project(end);
    ctx.strokeStyle = "rgba(140,154,175,.55)";
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
    ctx.fillStyle = "#8c9aaf";
    ctx.font = "11px monospace";
    ctx.fillText(label, b.x + 4, b.y - 4);
  });

  const qubit = currentStep().qubits[state.blochQubit];
  const vector = project({ x: qubit.bloch.x, y: qubit.bloch.z, z: qubit.bloch.y });
  ctx.strokeStyle = "#55d8ff";
  ctx.lineWidth = 3;
  ctx.shadowColor = "#55d8ff";
  ctx.shadowBlur = 12;
  ctx.beginPath();
  ctx.moveTo(cx, cy);
  ctx.lineTo(vector.x, vector.y);
  ctx.stroke();
  ctx.fillStyle = "#edf2f8";
  ctx.beginPath();
  ctx.arc(vector.x, vector.y, 5, 0, Math.PI * 2);
  ctx.fill();
  ctx.shadowBlur = 0;

  $("blochReadout").innerHTML = [
    ["X", qubit.bloch.x],
    ["Y", qubit.bloch.y],
    ["Z", qubit.bloch.z],
    ["Purity", qubit.purity],
  ]
    .map(([label, value]) => `<div class="readout-cell"><span>${label}</span><strong>${formatNumber(value)}</strong></div>`)
    .join("");
}

function renderProbabilities(states) {
  $("probabilityChart").innerHTML = states
    .map(
      (basis) => `<div class="probability-column">
        <span class="value">${formatNumber(basis.probability, 2)}</span>
        <div class="bar-track"><div class="bar" style="height:${basis.probability * 100}%"></div></div>
        <span class="basis-label">|${basis.basis}⟩</span>
      </div>`,
    )
    .join("");
}

function amplitudeTerm(item) {
  if (item.magnitude < 1e-9) return null;
  const sign = item.real < -1e-9 || (Math.abs(item.real) < 1e-9 && item.imag < 0) ? "−" : "+";
  const real = Math.abs(item.real);
  const imag = Math.abs(item.imag);
  let coefficient = "";
  if (real > 1e-9 && imag > 1e-9) coefficient = `(${formatNumber(real)} ${item.imag < 0 ? "−" : "+"} ${formatNumber(imag)}i)`;
  else if (real > 1e-9) coefficient = formatNumber(real);
  else coefficient = `${formatNumber(imag)}i`;
  return { sign, text: `${coefficient}|${item.basis}⟩` };
}

function renderState(states) {
  const terms = states.map(amplitudeTerm).filter(Boolean);
  $("stateEquation").innerHTML =
    "|ψ⟩ = " +
    terms
      .map((term, index) => `${index === 0 && term.sign === "+" ? "" : term.sign + " "}${term.text}`)
      .join(" ");
  $("amplitudeTable").innerHTML = states
    .map((item) => {
      const realWidth = Math.min(50, Math.abs(item.real) * 50);
      const imagWidth = Math.min(50, Math.abs(item.imag) * 50);
      const realLeft = item.real >= 0 ? 50 : 50 - realWidth;
      const imagLeft = item.imag >= 0 ? 50 : 50 - imagWidth;
      return `<div class="amplitude-row">
        <span class="basis">|${item.basis}⟩</span>
        <div class="complex-meter">
          <span class="real" style="left:${realLeft}%;width:${realWidth}%"></span>
          <span class="imag" style="left:${imagLeft}%;width:${imagWidth}%"></span>
        </div>
        <span>${formatNumber(item.magnitude)}</span>
      </div>`;
    })
    .join("");
}

function renderMeasurements() {
  const entries = Object.entries(state.result.counts).sort();
  const max = Math.max(...entries.map(([, count]) => count), 1);
  $("measurementChart").innerHTML = entries
    .map(
      ([basis, count]) => `<div class="measurement-row">
        <span>|${basis}⟩</span>
        <div class="measurement-track"><div class="measurement-fill" style="width:${(count / max) * 100}%"></div></div>
        <span>${count}</span>
      </div>`,
    )
    .join("");
}

function renderConcept() {
  const experiment = state.experiments[state.experimentKey];
  $("conceptCard").innerHTML = `<h4>${experiment.name}</h4><p>${experiment.description}</p>`;
}

function moveStep(delta) {
  if (!state.result) return;
  state.step = Math.max(0, Math.min(state.result.steps.length - 1, state.step + delta));
  renderAll();
}

function switchStudyView(view) {
  document.querySelectorAll("[data-study-tab]").forEach((button) => {
    button.classList.toggle("active", button.dataset.studyTab === view);
  });
  document.querySelectorAll("[data-study-view]").forEach((panel) => {
    panel.classList.toggle("active", panel.dataset.studyView === view);
  });
  const stages = {
    circuit: [1, 2],
    measurement: [3],
    algorithms: [4],
    tensor: [5],
    benchmark: [6],
  };
  document.querySelectorAll(".curriculum-card").forEach((card) => {
    card.classList.toggle("active", stages[view].includes(Number(card.dataset.stage)));
  });
  if (view === "circuit" && state.result) renderBloch();
}

function renderCurriculum() {
  $("curriculumStrip").innerHTML = state.curriculum
    .map(
      (stage) => `<article class="curriculum-card" data-stage="${stage.stage}">
        <span>STAGE ${String(stage.stage).padStart(2, "0")}</span>
        <strong>${stage.name}</strong>
        <small>${stage.subtitle}</small>
      </article>`,
    )
    .join("");
  switchStudyView("circuit");
}

function probabilityBars(target, states) {
  $(target).innerHTML = states
    .filter((item) => item.probability > 1e-10)
    .map(
      (item) => `<div class="mini-bar">
        <span>|${item.basis}⟩</span>
        <div class="mini-track"><div class="mini-fill" style="width:${item.probability * 100}%"></div></div>
        <span>${formatNumber(item.probability, 2)}</span>
      </div>`,
    )
    .join("");
}

async function runMeasurement() {
  $("measureBtn").disabled = true;
  try {
    const outcome = $("measureOutcome").value;
    const data = await api("/api/measure", {
      method: "POST",
      body: JSON.stringify({
        numQubits: 2,
        qubit: Number($("measureQubit").value),
        outcome: outcome === "" ? null : Number(outcome),
        operations: [
          { gate: "H", target: 0 },
          { gate: "CNOT", control: 0, target: 1 },
        ],
      }),
    });
    probabilityBars("measureBefore", data.before.states);
    probabilityBars("measureAfter", data.after.states);
    $("measureSummary").textContent =
      `Measured q${data.measurement.qubit} = ${data.measurement.outcome} with branch probability ` +
      `${formatNumber(data.measurement.probability, 3)}. Bell correlation collapses the other qubit consistently.`;
  } catch (error) {
    $("measureSummary").textContent = error.message;
  } finally {
    $("measureBtn").disabled = false;
  }
}

function renderDensity(target, matrix) {
  const size = matrix.length;
  $(target).style.gridTemplateColumns = `repeat(${size}, 1fr)`;
  $(target).innerHTML = matrix
    .flat()
    .map((value) => {
      const magnitude = Math.hypot(value.real, value.imag);
      const alpha = 0.08 + magnitude * 0.92;
      return `<div class="density-cell" title="|ρ|=${formatNumber(magnitude)}" style="background:rgba(85,216,255,${alpha})"></div>`;
    })
    .join("");
}

async function runNoise() {
  $("noiseBtn").disabled = true;
  try {
    const probability = Number($("noiseProbability").value);
    const preparation = $("noisePreparation").value;
    const data = await api("/api/noise", {
      method: "POST",
      body: JSON.stringify({
        channel: $("noiseChannel").value,
        probability,
        preparation,
        target: 0,
      }),
    });
    renderDensity("densityBefore", data.before.matrix);
    renderDensity("densityAfter", data.after.matrix);
    $("noiseMetrics").innerHTML = [
      ["p", data.probability],
      ["Initial purity", data.before.purity],
      ["Final purity", data.after.purity],
      ["Fidelity", data.fidelity],
    ]
      .map(
        ([label, value]) =>
          `<div class="data-metric"><span>${label}</span><strong>${formatNumber(value)}</strong></div>`,
      )
      .join("");
    $("noiseSummary").textContent =
      `${data.channelInfo.name}: ${data.channelInfo.description} ` +
      `At p=${formatNumber(probability, 2)}, the final purity is ${formatNumber(data.after.purity)}.`;
  } catch (error) {
    $("noiseSummary").textContent = error.message;
  } finally {
    $("noiseBtn").disabled = false;
  }
}

function renderAlgorithmCircuit(numQubits, operations) {
  const svg = $("algorithmCircuitSvg");
  const width = Math.max(650, 90 + operations.length * 58);
  const height = Math.max(150, 42 + numQubits * 44);
  const yFor = (qubit) => 36 + qubit * 44;
  const pieces = [];
  for (let qubit = 0; qubit < numQubits; qubit += 1) {
    pieces.push(`<text x="8" y="${yFor(qubit) + 4}" fill="#8c9aaf" font-size="10" font-family="monospace">q${qubit}</text>`);
    pieces.push(`<line x1="38" y1="${yFor(qubit)}" x2="${width - 14}" y2="${yFor(qubit)}" stroke="#3b4b65"/>`);
  }
  operations.forEach((operation, index) => {
    const x = 68 + index * 58;
    const y = yFor(operation.target);
    if (operation.control != null) {
      const cy = yFor(operation.control);
      pieces.push(`<line x1="${x}" y1="${cy}" x2="${x}" y2="${y}" stroke="#9c7cff" stroke-width="1.5"/>`);
      pieces.push(`<circle cx="${x}" cy="${cy}" r="4" fill="#9c7cff"/>`);
      pieces.push(`<rect x="${x - 15}" y="${y - 14}" width="30" height="28" rx="4" fill="#17162a" stroke="#9c7cff"/>`);
    } else {
      pieces.push(`<rect x="${x - 15}" y="${y - 14}" width="30" height="28" rx="4" fill="#102330" stroke="#55d8ff"/>`);
    }
    pieces.push(`<text x="${x}" y="${y + 4}" text-anchor="middle" fill="${operation.control == null ? "#55d8ff" : "#c9baff"}" font-size="8" font-family="monospace">${operation.gate}</text>`);
  });
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  svg.innerHTML = pieces.join("");
}

function horizontalProbabilityBars(states) {
  $("algorithmProbabilities").innerHTML = states
    .map(
      (item) => `<div class="horizontal-bar">
        <span>|${item.basis}⟩</span>
        <div class="horizontal-track"><div class="horizontal-fill" style="width:${item.probability * 100}%"></div></div>
        <span>${formatNumber(item.probability, 3)}</span>
      </div>`,
    )
    .join("");
}

async function runAlgorithm() {
  $("algorithmBtn").disabled = true;
  try {
    const key = $("algorithmSelect").value;
    const variant = $("algorithmVariant").value.trim() || null;
    const data = await api("/api/algorithm", {
      method: "POST",
      body: JSON.stringify({ key, variant, shots: 1024, seed: 7 }),
    });
    $("algorithmTitle").textContent = data.info.name;
    if (key === "teleportation") {
      renderAlgorithmCircuit(3, [
        { gate: "H", target: 1 },
        { gate: "CNOT", control: 1, target: 2 },
        { gate: "CNOT", control: 0, target: 1 },
        { gate: "H", target: 0 },
      ]);
      $("algorithmAnalysis").textContent =
        `All four measurement branches have probability 0.25. The mean fidelity after classical correction is ` +
        `${formatNumber(data.branches.reduce((sum, branch) => sum + branch.fidelity, 0) / data.branches.length)}.`;
      $("algorithmProbabilities").innerHTML = data.branches
        .map(
          (branch) => `<div class="horizontal-bar">
            <span>${branch.measurement}</span>
            <div class="horizontal-track"><div class="horizontal-fill" style="width:${branch.probability * 100}%"></div></div>
            <span>F=${formatNumber(branch.fidelity, 2)}</span>
          </div>`,
        )
        .join("");
      $("algorithmSteps").innerHTML = data.snapshots
        .map(
          (step, index) => `<div class="trace-row"><span>${index}</span><strong>${step.label}</strong><small>${step.states.filter((item) => item.probability > 1e-9).length} basis states</small></div>`,
        )
        .join("");
      return;
    }
    const result = data.result;
    renderAlgorithmCircuit(result.numQubits, result.operations);
    horizontalProbabilityBars(result.steps.at(-1).states);
    $("algorithmAnalysis").textContent = `${data.info.concept} Expected result: ${data.analysis.expected}.`;
    $("algorithmSteps").innerHTML = result.steps
      .map(
        (step) => `<div class="trace-row">
          <span>${String(step.index).padStart(2, "0")}</span>
          <strong>${step.label}</strong>
          <small>${step.states.filter((item) => item.probability > 1e-9).length} active basis</small>
        </div>`,
      )
      .join("");
  } catch (error) {
    $("algorithmAnalysis").textContent = error.message;
  } finally {
    $("algorithmBtn").disabled = false;
  }
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${formatNumber(bytes / 1024, 1)} KiB`;
  return `${formatNumber(bytes / 1024 ** 2, 1)} MiB`;
}

async function runMps() {
  $("mpsBtn").disabled = true;
  try {
    const data = await api("/api/mps", {
      method: "POST",
      body: JSON.stringify({
        numQubits: Number($("mpsQubits").value),
        maxBond: Number($("mpsBond").value),
      }),
    });
    $("tensorChain").innerHTML = data.tensorShapes
      .map((shape, index) => {
        const node = `<div class="tensor-node">A${index}<br>${shape.join("×")}</div>`;
        const link =
          index < data.bondDimensions.length
            ? `<div class="tensor-link"><span>χ=${data.bondDimensions[index]}</span></div>`
            : "";
        return node + link;
      })
      .join("");
    $("mpsMetrics").innerHTML = [
      ["Fidelity", data.fidelity],
      ["Max bond", data.maxBondDimension],
      ["MPS memory", formatBytes(data.memoryBytes)],
      ["State vector", formatBytes(data.stateVectorMemoryBytes)],
    ]
      .map(
        ([label, value]) =>
          `<div class="data-metric"><span>${label}</span><strong>${typeof value === "number" ? formatNumber(value) : value}</strong></div>`,
      )
      .join("");
    const max = Math.max(...data.bondDimensions, 1);
    $("bondChart").innerHTML = data.bondDimensions
      .map(
        (bond, index) => `<div class="bond-column"><span>${bond}</span><div><i style="height:${(bond / max) * 100}%"></i></div><span>${index}|${index + 1}</span></div>`,
      )
      .join("");
    $("svdTrace").innerHTML = data.decompositions
      .map(
        (item, index) => `<div class="trace-row">
          <span>${index + 1}</span>
          <strong>bond ${item.bond}: keep ${item.kept}</strong>
          <small>discarded ${item.discardedWeight.toExponential(2)}</small>
        </div>`,
      )
      .join("");
  } catch (error) {
    $("svdTrace").innerHTML = `<div class="result-callout">${error.message}</div>`;
  } finally {
    $("mpsBtn").disabled = false;
  }
}

function renderLineChart(target, rows, firstKey, secondKey, logarithmic = false) {
  const svg = $(target);
  const width = 680;
  const height = 260;
  const pad = { left: 56, right: 20, top: 20, bottom: 38 };
  const transform = (value) => (logarithmic ? Math.log10(Math.max(value, 1e-12)) : value);
  const values = rows.flatMap((row) => [transform(row[firstKey]), transform(row[secondKey])]);
  const minValue = Math.min(...values, 0);
  const maxValue = Math.max(...values, 1e-9);
  const x = (index) => pad.left + (index / Math.max(1, rows.length - 1)) * (width - pad.left - pad.right);
  const y = (value) =>
    height -
    pad.bottom -
    ((transform(value) - minValue) / Math.max(1e-12, maxValue - minValue)) *
      (height - pad.top - pad.bottom);
  const pathFor = (key) =>
    rows.map((row, index) => `${index ? "L" : "M"}${x(index)},${y(row[key])}`).join(" ");
  const pointsFor = (key, color) =>
    rows.map((row, index) => `<circle cx="${x(index)}" cy="${y(row[key])}" r="3" fill="${color}"/>`).join("");
  svg.innerHTML = `
    <line x1="${pad.left}" y1="${height - pad.bottom}" x2="${width - pad.right}" y2="${height - pad.bottom}" stroke="#3b4b65"/>
    <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${height - pad.bottom}" stroke="#3b4b65"/>
    <path d="${pathFor(firstKey)}" fill="none" stroke="#55d8ff" stroke-width="2"/>
    <path d="${pathFor(secondKey)}" fill="none" stroke="#9c7cff" stroke-width="2"/>
    ${pointsFor(firstKey, "#55d8ff")}${pointsFor(secondKey, "#9c7cff")}
    ${rows.map((row, index) => `<text x="${x(index)}" y="${height - 15}" text-anchor="middle" fill="#8c9aaf" font-size="9">${row.numQubits}</text>`).join("")}
    <text x="${pad.left + 8}" y="16" fill="#55d8ff" font-size="10">State vector</text>
    <text x="${pad.left + 90}" y="16" fill="#9c7cff" font-size="10">MPS</text>`;
}

async function runBenchmark() {
  $("benchmarkBtn").disabled = true;
  $("benchmarkSummary").textContent = "Running both simulators on the same GHZ circuit...";
  try {
    const data = await api("/api/benchmark", {
      method: "POST",
      body: JSON.stringify({
        maxQubits: Number($("benchmarkQubits").value),
        maxBond: Number($("mpsBond").value),
      }),
    });
    renderLineChart("timeChart", data.rows, "stateVectorSeconds", "mpsSeconds", true);
    renderLineChart("memoryChart", data.rows, "stateVectorBytes", "mpsBytes", true);
    $("benchmarkTable").innerHTML = `
      <thead><tr><th>Qubits</th><th>SV time</th><th>MPS time</th><th>SV memory</th><th>MPS memory</th><th>χ</th><th>Fidelity</th></tr></thead>
      <tbody>${data.rows
        .map(
          (row) => `<tr><td>${row.numQubits}</td><td>${row.stateVectorSeconds.toExponential(2)}s</td><td>${row.mpsSeconds.toExponential(2)}s</td><td>${formatBytes(row.stateVectorBytes)}</td><td>${formatBytes(row.mpsBytes)}</td><td>${row.maxBondDimension}</td><td>${formatNumber(row.fidelity, 6)}</td></tr>`,
        )
        .join("")}</tbody>`;
    const last = data.rows.at(-1);
    $("benchmarkSummary").textContent =
      `${data.workload}: at ${last.numQubits} qubits, the GHZ MPS still has maximum bond dimension ` +
      `${last.maxBondDimension} and fidelity ${formatNumber(last.fidelity, 6)}. State-vector memory grows exponentially, while the MPS remains compact for this low-entanglement circuit.`;
  } catch (error) {
    $("benchmarkSummary").textContent = error.message;
  } finally {
    $("benchmarkBtn").disabled = false;
  }
}

function bindEvents() {
  document.querySelectorAll("[data-study-tab]").forEach((button) => {
    button.addEventListener("click", () => switchStudyView(button.dataset.studyTab));
  });
  $("experimentSelect").addEventListener("change", (event) => loadExperiment(event.target.value));
  $("qubitCount").addEventListener("change", (event) => {
    state.numQubits = Number(event.target.value);
    state.operations = state.operations.filter(
      (operation) =>
        operation.target < state.numQubits &&
        (operation.control == null || operation.control < state.numQubits),
    );
    populateQubitOptions();
    renderOperationList();
    runCircuit();
  });
  $("runBtn").addEventListener("click", runCircuit);
  $("clearBtn").addEventListener("click", () => {
    state.operations = [];
    renderOperationList();
    runCircuit();
  });
  $("prevStep").addEventListener("click", () => moveStep(-1));
  $("nextStep").addEventListener("click", () => moveStep(1));
  $("stepSlider").addEventListener("input", (event) => {
    state.step = Number(event.target.value);
    renderAll();
  });
  $("blochQubit").addEventListener("change", (event) => {
    state.blochQubit = Number(event.target.value);
    renderBloch();
  });
  const canvas = $("blochCanvas");
  canvas.addEventListener("pointerdown", (event) => {
    state.drag = { x: event.clientX, y: event.clientY };
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener("pointermove", (event) => {
    if (!state.drag) return;
    state.view.yaw += (event.clientX - state.drag.x) * 0.008;
    state.view.pitch = Math.max(
      -1.3,
      Math.min(1.3, state.view.pitch + (event.clientY - state.drag.y) * 0.008),
    );
    state.drag = { x: event.clientX, y: event.clientY };
    renderBloch();
  });
  canvas.addEventListener("pointerup", () => {
    state.drag = null;
  });
  $("measureBtn").addEventListener("click", runMeasurement);
  $("noiseBtn").addEventListener("click", runNoise);
  $("noiseProbability").addEventListener("input", runNoise);
  $("algorithmBtn").addEventListener("click", runAlgorithm);
  $("algorithmSelect").addEventListener("change", () => {
    const defaults = {
      deutsch_jozsa: "balanced",
      bernstein_vazirani: "101",
      grover: "11",
      qft: "101",
      teleportation: "",
    };
    $("algorithmVariant").value = defaults[$("algorithmSelect").value] || "";
    runAlgorithm();
  });
  $("mpsBtn").addEventListener("click", runMps);
  $("benchmarkBtn").addEventListener("click", runBenchmark);
  window.addEventListener("resize", () => state.result && renderBloch());
}

async function initialize() {
  populatePalette();
  bindEvents();
  try {
    const data = await api("/api/catalog");
    state.experiments = data.experiments;
    state.curriculum = data.curriculum;
    state.algorithms = data.algorithms;
    state.noiseChannels = data.noiseChannels;
    renderCurriculum();
    $("experimentSelect").innerHTML = Object.entries(state.experiments)
      .map(([key, experiment]) => `<option value="${key}">${experiment.name}</option>`)
      .join("");
    $("noiseChannel").innerHTML = Object.entries(state.noiseChannels)
      .map(([key, channel]) => `<option value="${key}">${channel.name}</option>`)
      .join("");
    $("noiseChannel").value = "phase_damping";
    $("algorithmSelect").innerHTML = Object.entries(state.algorithms)
      .map(([key, algorithm]) => `<option value="${key}">${algorithm.name}</option>`)
      .join("");
    $("algorithmSelect").value = "grover";
    $("algorithmVariant").value = "11";
    $("experimentSelect").value = state.experimentKey;
    loadExperiment(state.experimentKey);
    await Promise.all([runMeasurement(), runNoise(), runAlgorithm(), runMps()]);
    const requestedView = new URLSearchParams(window.location.search).get("view");
    const allowedViews = new Set(["circuit", "measurement", "algorithms", "tensor", "benchmark"]);
    if (allowedViews.has(requestedView)) {
      switchStudyView(requestedView);
      if (requestedView === "benchmark") await runBenchmark();
    }
  } catch (error) {
    setStatus(error.message, true);
  }
}

initialize();
