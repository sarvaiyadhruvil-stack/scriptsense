import React from "react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";

export const TrendChart = ({ data = [] }) => {
  // Map data to chart format
  const chartData = data.map((d, index) => ({
    name: `Doc ${index + 1}`,
    ai: d.ai_probability,
    human: d.human_probability,
    file: d.file_name
  })).reverse(); // Oldest to newest

  if (chartData.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-slate-500">
        <p className="text-sm">Not enough data to plot trends. Try uploading some files.</p>
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="colorAi" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.2}/>
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
            </linearGradient>
            <linearGradient id="colorHuman" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10b981" stopOpacity={0.2}/>
              <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey="name" stroke="#64748b" fontSize={11} />
          <YAxis stroke="#64748b" fontSize={11} domain={[0, 100]} />
          <Tooltip
            contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
            labelStyle={{ color: "#94a3b8" }}
            itemStyle={{ color: "#f1f5f9" }}
            formatter={(value, name) => [
              `${value.toFixed(1)}%`,
              name === "ai" ? "AI Probability" : "Human Authenticity"
            ]}
          />
          <Area type="monotone" dataKey="ai" stroke="#ef4444" fillOpacity={1} fill="url(#colorAi)" strokeWidth={2} />
          <Area type="monotone" dataKey="human" stroke="#10b981" fillOpacity={1} fill="url(#colorHuman)" strokeWidth={2} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};
