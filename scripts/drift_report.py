from pathlib import Path

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

ROOT = Path(__file__).resolve().parents[1]
reference = pd.read_csv(ROOT / "data" / "churn_v1.csv")
current = pd.read_csv(ROOT / "data" / "churn_v2.csv")

current = current.rename(columns={"monthly_fee": "monthly_charges"})

features = [
    "tenure_months",
    "monthly_charges",
    "contract",
    "internet_service",
    "support_calls",
    "churn",
]

reference = reference[features].copy()
current = current[features].copy()

report = Report(metrics=[DataDriftPreset()])
snapshot = report.run(
    reference_data=reference,
    current_data=current,
)

output_dir = ROOT / "artifacts" / "drift"
output_dir.mkdir(parents=True, exist_ok=True)

snapshot.save_html(str(output_dir / "drift_report.html"))
snapshot.save_json(str(output_dir / "drift_report.json"))

print("Drift report created successfully:")
print(output_dir / "drift_report.html")
print(output_dir / "drift_report.json")
