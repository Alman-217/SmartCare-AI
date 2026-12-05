const FIELDS = [
  { key: "incoming_patients_per_hour", label: "Patients / hour", step: 1 },
  { key: "doctors", label: "Doctors", step: 1 },
  { key: "nurses", label: "Nurses", step: 1 },
  { key: "xray_machines", label: "X-ray machines", step: 1 },
  { key: "ct_machines", label: "CT machines", step: 1 },
  { key: "beds", label: "Beds", step: 1 },
  { key: "emergency_fraction", label: "Emergency share (0–1)", step: 0.05 },
  { key: "hours", label: "Hours to simulate", step: 1 },
];

export default function InputsForm({ values, onChange }) {
  return (
    <div className="field-grid">
      {FIELDS.map((f) => (
        <div className="field" key={f.key}>
          <label htmlFor={f.key}>{f.label}</label>
          <input
            id={f.key}
            type="number"
            step={f.step}
            value={values[f.key]}
            onChange={(e) =>
              onChange({ ...values, [f.key]: parseFloat(e.target.value) })
            }
          />
        </div>
      ))}
    </div>
  );
}