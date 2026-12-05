import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const COLORS = {
  emergency: "#0f4c42",
  xray: "#c67c1e",
  ct: "#b23a3a",
  beds: "#4d5d59",
  pharmacy: "#5b7fb0",
};

export default function QueueChart({ timeline }) {
  if (!timeline || timeline.length === 0) return null;

  const data = timeline.map((snap) => {
    const row = { hour: `${snap.hour}:00` };
    for (const [resource, entry] of Object.entries(snap.resources)) {
      row[resource] = entry.queue;
    }
    return row;
  });

  const resources = Object.keys(timeline[0].resources);

  return (
    <ResponsiveContainer width="100%" height={280}>
      <LineChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#d8ded9" />
        <XAxis dataKey="hour" tick={{ fontSize: 12, fontFamily: "IBM Plex Mono" }} />
        <YAxis tick={{ fontSize: 12, fontFamily: "IBM Plex Mono" }} label={{ value: "Queue", angle: -90, position: "insideLeft", fontSize: 12 }} />
        <Tooltip contentStyle={{ fontFamily: "IBM Plex Mono", fontSize: 12 }} />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        {resources.map((r) => (
          <Line
            key={r}
            type="monotone"
            dataKey={r}
            stroke={COLORS[r] || "#333"}
            strokeWidth={2}
            dot={false}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}