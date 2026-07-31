import React from "react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { formatDate } from "../../utils/formatters";

export const WritingEvolutionChart = ({ submissions = [] }) => {
  // Sort chronological (oldest to newest)
  const chartData = [...submissions]
    .map((s, idx) => ({
      name: `Doc ${idx + 1}`,
      ai: s.ai_probability,
      date: formatDate(s.created_at),
      file: s.file_name
    }))
    .reverse();

  if (chartData.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-slate-500">
        <p className="text-sm">No historical writing trends recorded.</p>
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="colorEvolution" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6366f1" stopOpacity={0.2}/>
              <stop offset="95%" stopColor="#6366f1" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey="name" stroke="#64748b" fontSize={11} />
          <YAxis stroke="#64748b" fontSize={11} domain={[0, 100]} />
          <Tooltip
            contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
            labelStyle={{ color: "#94a3b8" }}
            itemStyle={{ color: "#f1f5f9" }}
            formatter={(value) => [`${value}%`, "AI Probability"]}
          />
          <Area
            type="monotone"
            dataKey="ai"
            stroke="#6366f1"
            fillOpacity={1}
            fill="url(#colorEvolution)"
            strokeWidth={2.5}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};
export default WritingEvolutionChart;
