"""
FastAPI backend for the hospital bottleneck predictor.

Flow: React dashboard -> HTTP -> FastAPI -> trained sklearn models -> JSON
back to the dashboard for charts and the "what-if" simulator.
"""

import os
from typing import Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import database
from simulator import BASE_SERVICE_MINUTES, RESOURCES

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")

app = FastAPI(title="Hospital Bottleneck Predictor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_regressor = None
_classifier = None
_feature_columns: List[str] = []


@app.on_event("startup")
def load_models_and_db():
    global _regressor, _classifier, _feature_columns
    database.init_db()
    reg_path = os.path.join(MODEL_DIR, "queue_regressor.joblib")
    clf_path = os.path.join(MODEL_DIR, "bottleneck_classifier.joblib")
    cols_path = os.path.join(MODEL_DIR, "feature_columns.joblib")
    if not (os.path.exists(reg_path) and os.path.exists(clf_path)):
        raise RuntimeError(
            "No trained models found. Run `python train_model.py` in backend/ first."
        )
    _regressor = joblib.load(reg_path)
    _classifier = joblib.load(clf_path)
    _feature_columns = joblib.load(cols_path)
    
class ResourceState(BaseModel):
    resource: str
    capacity: int
    current_queue: float
    arrivals: float
    emergency_cases: float = 0
    service_minutes: Optional[float] = None
    hour: int = 8


class PredictRequest(BaseModel):
    state: ResourceState
    horizons_minutes: List[int] = Field(default=[30, 60, 90])


class HospitalInputs(BaseModel):
    incoming_patients_per_hour: float = 25
    doctors: int = 6
    nurses: int = 12
    xray_machines: int = 2
    ct_machines: int = 1
    beds: int = 15
    emergency_fraction: float = 0.20
    hours: int = 6
    start_hour: int = 8


class WhatIfRequest(BaseModel):
    baseline: HospitalInputs
    scenario: HospitalInputs


# Rough share of arrivals that head to each resource, matching simulator.py
ARRIVAL_SPLIT = {"emergency": None, "xray": 0.45, "ct": 0.20, "beds": 0.15, "pharmacy": 0.55}


def _row_features(row: dict) -> pd.DataFrame:
    base = {c: 0 for c in _feature_columns}
    for key in ["hour", "capacity", "arrivals", "emergency_cases", "current_queue", "service_minutes"]:
        if key in base:
            base[key] = row[key]
    base["throughput_per_hour"] = row["throughput_per_hour"]
    res_col = f"resource_{row['resource']}"
    if res_col in base:
        base[res_col] = 1
    return pd.DataFrame([base])[_feature_columns]


def _predict_one_step(row: dict) -> Dict[str, float]:
    X = _row_features(row)
    next_queue = float(max(0.0, _regressor.predict(X)[0]))
    bottleneck_prob = float(_classifier.predict_proba(X)[0][1])
    return {"next_queue": round(next_queue, 1), "bottleneck_probability": round(bottleneck_prob, 3)}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/predict")
def predict(req: PredictRequest):
    """Predict queue size at several minute-horizons for one resource."""
    s = req.state
    if s.resource not in RESOURCES:
        raise HTTPException(400, f"resource must be one of {RESOURCES}")
    service_minutes = s.service_minutes or BASE_SERVICE_MINUTES[s.resource]
    throughput_per_hour = max(1.0, 60.0 / service_minutes * s.capacity)

    results = []
    queue = s.current_queue
    hour = s.hour
    minutes_elapsed = 0
    step_minutes = 30
    for target in sorted(req.horizons_minutes):
        while minutes_elapsed < target:
            row = {
                "resource": s.resource,
                "hour": hour,
                "capacity": s.capacity,
                "arrivals": s.arrivals * (step_minutes / 60.0),
                "emergency_cases": s.emergency_cases * (step_minutes / 60.0),
                "current_queue": queue,
                "service_minutes": service_minutes,
                "throughput_per_hour": throughput_per_hour,
            }
            out = _predict_one_step(row)
            queue = out["next_queue"]
            minutes_elapsed += step_minutes
            hour = hour + (1 if minutes_elapsed % 60 == 0 else 0)
        results.append(
            {
                "horizon_minutes": target,
                "predicted_queue": round(queue, 1),
                "bottleneck_probability": out["bottleneck_probability"],
            }
        )
    return {"resource": s.resource, "predictions": results}


def _run_simulation(inputs: HospitalInputs) -> List[dict]:
    capacities = {
        "emergency": max(1, inputs.doctors),
        "xray": max(1, inputs.xray_machines),
        "ct": max(1, inputs.ct_machines),
        "beds": max(1, inputs.beds),
        "pharmacy": max(1, inputs.nurses // 4),
    }
    queues = {r: 0.0 for r in RESOURCES}
    timeline = []

    for step in range(inputs.hours):
        hour = (inputs.start_hour + step) % 24
        arrivals_base = inputs.incoming_patients_per_hour
        emergency_cases = arrivals_base * inputs.emergency_fraction

        hour_snapshot = {"hour": hour, "resources": {}}
        for r in RESOURCES:
            arrivals = emergency_cases if r == "emergency" else arrivals_base * ARRIVAL_SPLIT[r]
            service_minutes = BASE_SERVICE_MINUTES[r]
            throughput_per_hour = max(1.0, 60.0 / service_minutes * capacities[r])
            row = {
                "resource": r,
                "hour": hour,
                "capacity": capacities[r],
                "arrivals": arrivals,
                "emergency_cases": emergency_cases if r == "emergency" else 0,
                "current_queue": queues[r],
                "service_minutes": service_minutes,
                "throughput_per_hour": throughput_per_hour,
            }
            out = _predict_one_step(row)
            queues[r] = out["next_queue"]
            status = (
                "severe" if out["bottleneck_probability"] > 0.66
                else "warning" if out["bottleneck_probability"] > 0.33
                else "normal"
            )
            hour_snapshot["resources"][r] = {
                "queue": out["next_queue"],
                "bottleneck_probability": out["bottleneck_probability"],
                "status": status,
                "capacity": capacities[r],
            }
        timeline.append(hour_snapshot)

    return timeline


@app.post("/api/simulate")
def simulate(inputs: HospitalInputs):
    timeline = _run_simulation(inputs)
    database.save_run(inputs.dict(), timeline)
    return {"timeline": timeline}


@app.post("/api/whatif")
def whatif(req: WhatIfRequest):
    return {
        "baseline": _run_simulation(req.baseline),
        "scenario": _run_simulation(req.scenario),
    }


@app.get("/api/history")
def history(limit: int = 20):
    return {"runs": database.recent_runs(limit)}