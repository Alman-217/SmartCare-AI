export default function ResourceStatus({ snapshot }) {
  const resources = ["emergency", "xray", "ct", "beds", "pharmacy"];

  return (
    <div className="resource-list">
      {resources.map((r) => {
        const entry = snapshot?.resources?.[r];
        const status = entry?.status ?? "normal";
        const queue = entry ? entry.queue.toFixed(1) : "—";
        return (
          <div key={r} className={`resource-row status-${status}`}>
            <span className="resource-name">{r}</span>
            <span className="resource-queue">{queue}</span>
          </div>
        );
      })}
    </div>
  );
}