import React from "react";

export default function StatCard({ title, value, subtitle, icon, color = "bg-indigo-600" }) {
  return (
    <div className="bg-slate-900/60 backdrop-blur-md rounded-2xl p-6 border border-slate-800/80 shadow-xl flex items-center gap-4 hover:border-slate-700/50 transition-all duration-300">
      <div className={`p-4 rounded-xl text-white ${color} flex items-center justify-center`}>
        {icon}
      </div>
      <div>
        <p className="text-sm font-medium text-slate-400">{title}</p>
        <p className="text-2xl font-bold text-slate-100 mt-1">{value}</p>
        {subtitle && <p className="text-xs text-slate-500 mt-1">{subtitle}</p>}
      </div>
    </div>
  );
}
