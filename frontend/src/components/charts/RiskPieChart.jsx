import React from "react";
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from "recharts";

export const RiskPieChart = ({ submissions = [] }) => {
  // Count risks
  let low = 0, medium = 0, high = 0;
  
  submissions.forEach((s) => {
    const score = s.ai_probability;
    if (score >= 70) high++;
    else if (score >= 40) medium++;
    else low++;
  });

  const data = [
    { name: "Low Risk (<40%)", value: low, color: "#10b981" },
    { name: "Medium Risk (40-69%)", value: medium, color: "#f59e0b" },
    { name: "High Risk (>=70%)", value: high, color: "#ef4444" }
  ].filter(d => d.value > 0);

  if (submissions.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center text-slate-500">
        <p className="text-sm font-light">No risk distribution available.</p>
      </div>
    );
  }

  return (
    <div className="h-64 w-full flex items-center justify-center">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={60}
            outerRadius={80}
            paddingAngle={5}
            dataKey="value"
          >
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155", borderRadius: "8px" }}
            itemStyle={{ color: "#f1f5f9" }}
          />
          <Legend
            verticalAlign="bottom"
            height={36}
            iconType="circle"
            formatter={(value) => <span className="text-xs text-slate-400">{value}</span>}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
};
export default RiskPieChart;
