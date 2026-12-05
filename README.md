"""
Synthetic hospital operations simulator.

Generates hour-by-hour hospital state data so the ML model has something
to learn from, since real hospital operational data isn't available for
a competition project. The relationships below are hand-tuned to be
plausible (more arrivals + fewer resources -> longer queues) rather than
pulled from a real dataset, so treat the numbers as illustrative.
"""

import numpy as np
import pandas as pd

RESOURCES = ["emergency", "xray", "ct", "beds", "pharmacy"]

# Rough service-time-per-patient in minutes, used to size queue growth.
BASE_SERVICE_MINUTES = {
    "emergency": 25,
    "xray": 12,
    "ct": 20,
    "beds": 180,
    "pharmacy": 8,
}

# Base capacity units for each resource (doctors, machines, beds, etc.)
BASE_CAPACITY = {
    "emergency": 6,
    "xray": 3,
    "ct": 2,
    "beds": 15,
    "pharmacy": 3,
}

# How many multiples of capacity a queue has to reach before we call it a
# bottleneck. Slower-turnover resources (beds) naturally carry bigger queues,
# so they need a higher bar than fast ones (pharmacy).
BOTTLENECK_MULTIPLIER = {
    "emergency": 2.5,
    "xray": 2.5,
    "ct": 2.5,
    "beds": 4.0,
    "pharmacy": 2.0,
}


def _hour_of_day_multiplier(hour: int) -> float:
    """Hospitals get busier in the morning and evening, quieter overnight."""
    return 0.55 + 0.45 * np.sin((hour - 6) / 24 * 2 * np.pi) ** 2 + (
        0.3 if 8 <= hour <= 12 or 17 <= hour <= 20 else 0.0
    )


def simulate_scenario(rng: np.random.Generator, hours: int = 24, start_queues=None):
    """Simulate one day (or `hours` hours) of a single hospital's operation.

    Returns a DataFrame with one row per (hour, resource) combination,
    including the queue at that hour and the queue one step ahead
    (the ML label).
    """
    capacity_scale = {
        r: max(1, int(round(BASE_CAPACITY[r] * rng.uniform(0.5, 1.5))))
        for r in RESOURCES
    }
    queues = {r: (start_queues or {}).get(r, rng.integers(0, 6)) for r in RESOURCES}
    emergency_rate = rng.uniform(0.05, 0.30)  # fraction of arrivals that are emergencies

    rows = []
    for t in range(hours):
        arrivals_base = rng.poisson(18 * _hour_of_day_multiplier(t % 24))
        emergency_cases = rng.binomial(arrivals_base, emergency_rate)

        # Split arrivals across resources with rough, plausible weights.
        split = {
            "emergency": emergency_cases,
            "xray": rng.binomial(arrivals_base, 0.45),
            "ct": rng.binomial(arrivals_base, 0.20),
            "beds": rng.binomial(arrivals_base, 0.15),
            "pharmacy": rng.binomial(arrivals_base, 0.55),
        }

        for r in RESOURCES:
            capacity = capacity_scale[r]
            service_minutes = BASE_SERVICE_MINUTES[r] * rng.uniform(0.85, 1.15)
            throughput_per_hour = max(1.0, (60.0 / service_minutes) * capacity)

            current_queue = queues[r]
            demand = split[r]
            served = min(current_queue + demand, throughput_per_hour)
            next_queue = max(0, current_queue + demand - served)

            rows.append(
                {
                    "hour": t,
                    "resource": r,
                    "capacity": capacity,
                    "arrivals": demand,
                    "emergency_cases": emergency_cases,
                    "current_queue": current_queue,
                    "service_minutes": round(service_minutes, 1),
                    "throughput_per_hour": round(throughput_per_hour, 2),
                    "next_queue": round(next_queue, 2),
                    # Label used for the classifier: is this heading toward a bottleneck?
                    "bottleneck": int(next_queue > capacity * BOTTLENECK_MULTIPLIER[r]),
                }
            )
            queues[r] = next_queue

    return pd.DataFrame(rows)


def generate_dataset(n_scenarios: int = 500, hours_per_scenario: int = 24, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    frames = []
    for i in range(n_scenarios):
        df = simulate_scenario(rng, hours=hours_per_scenario)
        df["scenario_id"] = i
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    data = generate_dataset()
    out_path = "hospital_data.csv"
    data.to_csv(out_path, index=False)
    print(f"Wrote {len(data)} rows across {data['scenario_id'].nunique()} scenarios to {out_path}")
    print(data.groupby("resource")["bottleneck"].mean().rename("bottleneck_rate"))
