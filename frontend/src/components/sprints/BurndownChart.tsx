import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";
import { SprintSnapshot } from "@/types";

interface BurndownChartProps {
  snapshots: SprintSnapshot[];
  totalPoints: number;
}

export function BurndownChart({ snapshots, totalPoints }: BurndownChartProps) {
  // Generate daily points timeline or fallback mock data if brand new sprint
  const data = snapshots.length > 0
    ? snapshots.map((s) => ({
        date: s.snapshot_date.split("T")[0],
        remaining: s.remaining_points,
        completed: s.completed_points,
        ideal: Math.max(
          0,
          totalPoints - (totalPoints / Math.max(snapshots.length, 1)) * snapshots.indexOf(s)
        ),
      }))
    : [
        { date: "Day 1", ideal: totalPoints, remaining: totalPoints },
        { date: "Day 2", ideal: totalPoints * 0.85, remaining: totalPoints },
        { date: "Day 3", ideal: totalPoints * 0.7, remaining: totalPoints * 0.85 },
        { date: "Day 4", ideal: totalPoints * 0.55, remaining: totalPoints * 0.7 },
        { date: "Day 5", ideal: totalPoints * 0.4, remaining: totalPoints * 0.5 },
        { date: "Day 6", ideal: totalPoints * 0.25, remaining: totalPoints * 0.3 },
        { date: "Day 7", ideal: 0, remaining: totalPoints * 0.1 },
      ];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-200">Sprint Burndown</h3>
          <p className="text-xs text-slate-400">
            Ideal trendline vs. actual remaining story points
          </p>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis
              dataKey="date"
              stroke="#64748b"
              fontSize={11}
              tickLine={false}
              axisLine={{ stroke: "#334155" }}
            />
            <YAxis
              stroke="#64748b"
              fontSize={11}
              tickLine={false}
              axisLine={{ stroke: "#334155" }}
              domain={[0, Math.ceil(totalPoints * 1.1) || 10]}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0f172a",
                borderColor: "#334155",
                borderRadius: "0.5rem",
                color: "#f8fafc",
                fontSize: "12px",
              }}
            />
            <Legend
              wrapperStyle={{ fontSize: "12px", paddingTop: "10px" }}
            />
            <Line
              type="monotone"
              dataKey="ideal"
              name="Ideal Burndown"
              stroke="#6366f1"
              strokeDasharray="5 5"
              strokeWidth={2}
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="remaining"
              name="Actual Remaining"
              stroke="#10b981"
              strokeWidth={2.5}
              activeDot={{ r: 5 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
