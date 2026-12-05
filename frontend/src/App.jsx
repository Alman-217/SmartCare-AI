import { useState } from "react";
import { api } from "./api";
import ResourceStatus from "./components/ResourceStatus";
import QueueChart from "./components/QueueChart";
import InputsForm from "./components/InputsForm";

const DEFAULT_INPUTS = {
  incoming_patients_per_hour: 25,
  doctors: 6,
  nurses: 12,
  xray_machines: 2,
  ct_machines: 1,
  beds: 15,
  emergency_fraction: 0.2,
  hours: 6,
  start_hour: 8,
};

function worstStatus(timeline) {
  if (!timeline || timeline.length === 0) return null;
  let worst = null;
  let worstResource = null;
  for (const snap of timeline) {
    for (const [resource, entry] of Object.entries(snap.resources)) {
      if (entry.status === "severe") {
        return { resource, hour: snap.hour, status: "severe" };
      }
      if (entry.status === "warning" && worst !== "severe") {
        worst = "warning";
        worstResource = resource;
      }
    }
  }
  return worst ? { resource: worstResource, status: worst } : null;
}

export default function App() {
  const [inputs, setInputs] = useState(DEFAULT_INPUTS);
  const [timeline, setTimeline] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [scenarioInputs, setScenarioInputs] = useState({ ...DEFAULT_INPUTS, xray_machines: 3 });
  const [comparison, setComparison] = useState(null);
  const [comparing, setComparing] = useState(false);

  async function runSimulation() {
    setLoading(true);
    setError(null);
    try {
      const result = await api.simulate(inputs);
      setTimeline(result.timeline);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function runWhatIf() {
    setComparing(true);
    setError(null);
    try {
      const result = await api.whatif(inputs, scenarioInputs);
      setComparison(result);
    } catch (e) {
      setError(e.message);
    } finally {
      setComparing(false);
    }
  }

  const latestSnapshot = timeline ? timeline[timeline.length - 1] : null;
  const alert = worstStatus(timeline);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          SmartCare AI
          <span>hospital bottleneck predictor</span>
        </div>
        <ResourceStatus snapshot={latestSnapshot} />
      </aside>

      <main className="main">
        <div className="page-header">
          <h1>Predicted queues, before they happen</h1>
          <p>
            Set today's staffing and patient load, run the forecast, and see
            which department is heading toward a bottleneck, then test a
            staffing change against the same forecast.
          </p>
        </div>

        <section className="panel">
          <h2>Hospital state</h2>
          <p className="panel-sub">
            These numbers feed the simulator hour by hour.
          </p>
          <InputsForm values={inputs} onChange={setInputs} />
          <button className="run-button" onClick={runSimulation} disabled={loading}>
            {loading ? "Simulating…" : "Run simulation"}
          </button>
          {error && <p className="error-note">{error}</p>}
        </section>

        {timeline && (
          <section className="panel">
            <h2>Predicted queue by resource</h2>
            <p className="panel-sub">
              Forecast across the next {inputs.hours} hour
              {inputs.hours === 1 ? "" : "s"}, starting at {inputs.start_hour}:00.
            </p>
            <QueueChart timeline={timeline} />
            {alert && (
              <div className="alert-banner">
                {alert.status === "severe" ? "Bottleneck predicted" : "Rising pressure"}:{" "}
                <strong style={{ textTransform: "capitalize" }}>{alert.resource}</strong> is
                trending toward a bottleneck within this window.
              </div>
            )}
          </section>
        )}

        <section className="panel">
          <h2>What-if: change one thing</h2>
          <p className="panel-sub">
            Adjust staffing or equipment below and compare against the hospital
            state above, over the same number of hours.
          </p>
          <InputsForm values={scenarioInputs} onChange={setScenarioInputs} />
          <button className="run-button" onClick={runWhatIf} disabled={comparing}>
            {comparing ? "Comparing…" : "Compare scenario"}
          </button>

          {comparison && (
            <div className="compare-grid">
              <CompareColumn title="Baseline" timeline={comparison.baseline} />
              <CompareColumn title="Scenario" timeline={comparison.scenario} />
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function CompareColumn({ title, timeline }) {
  const last = timeline[timeline.length - 1];
  return (
    <div className="compare-col">
      <h3>{title} — hour {last.hour}:00</h3>
      {Object.entries(last.resources).map(([resource, entry]) => (
        <div className="stat-line" key={resource}>
          <span style={{ textTransform: "capitalize" }}>{resource}</span>
          <span>
            <strong>{entry.queue.toFixed(1)}</strong>{" "}
            <span className={`status-pill status-${entry.status}`}>{entry.status}</span>
          </span>
        </div>
      ))}
    </div>
  );
}