# SmartCare AI 🏥

**Predicting hospital bottlenecks before they happen.**

SmartCare AI is a machine learning-powered hospital operations forecasting system designed to identify emerging resource bottlenecks before they escalate. By forecasting departmental queues and simulating operational changes, it helps hospital staff anticipate capacity constraints and make more informed resource allocation decisions.

## The Problem

Hospital overcrowding is rarely instantaneous. Shortages in beds, diagnostic equipment, medical staff and pharmacy capacity can build up over several hours before becoming critical.

SmartCare AI aims to address this by forecasting departmental demand and identifying resources approaching capacity.

## Key Features

- **Queue Forecasting:** Predicts departmental queue sizes hour by hour.
- **Bottleneck Detection:** Identifies resources at risk of becoming overloaded.
- **What-If Simulation:** Tests operational changes and compares predicted outcomes against the current scenario.
- **Resource Monitoring:** Accounts for doctors, nurses, beds, X-ray machines, CT scanners and pharmacy capacity.
- **Emergency Demand Analysis:** Incorporates emergency patient proportions into hospital demand modelling.

## Machine Learning Approach

Since real hospital operational datasets were unavailable, a synthetic data simulator was developed using Python, NumPy and pandas.

The simulator generates hospital scenarios incorporating:

- Hourly patient arrival patterns.
- Morning and evening demand fluctuations.
- Randomised resource capacities.
- Resource-specific service times.
- Different patient demand distributions across departments.
- Hour-by-hour queue progression.

By default, the simulator generates 500 scenarios, each covering 24 hours of hospital operations.

Two Random Forest models are trained using the generated data:

1. **Queue Regression Model:** Predicts the expected queue size for each hospital resource.
2. **Bottleneck Classification Model:** Estimates the probability of a resource developing a bottleneck.

*Note: Predictions are based on synthetic data and illustrative operational assumptions, not validated real-world hospital records.*

## Tech Stack

| Component | Technologies |
|---|---|
| Machine Learning | scikit-learn, NumPy, pandas |
| Backend | Python, FastAPI |
| Database | SQLite |
| Frontend | React, Vite |
| Visualisation | Recharts |

## Project Structure

```text
SmartCare-AI/
├── backend/
│   ├── models/
│   │   ├── bottleneck_classifier.joblib
│   │   ├── feature_columns.joblib
│   │   ├── metrics.json
│   │   └── queue_regressor.joblib
│   ├── database.py
│   ├── main.py
│   ├── simulator.py
│   ├── train_model.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── .gitignore
├── LICENSE
└── README.md
```

## Future Scope

- Training and validation using real hospital operational datasets.
- Integration with live hospital management systems.
- More granular forecasting across specialised departments.
- Improved forecasting