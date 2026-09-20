import React from "react";
import { AlertTriangle } from "lucide-react";

export function ScoreGauge({ score, documentScore, peakScore, localized }) {
  // score is 0-100 ai_probability
  const circumference = 2 * Math.PI * 45;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  let color = "text-emerald-500";
  if (score >= 40) color = "text-amber-500";
  if (score >= 70) color = "text-red-500";
  
  let label = "Human";
  if (score >= 40) label = "Mixed";
  if (score >= 70) label = "AI";

  return (
    <div className="flex flex-col items-center justify-center py-4 relative">
      <div className="relative w-40 h-40">
        <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
          <circle
            className="text-slate-800"
            strokeWidth="8"
            stroke="currentColor"
            fill="transparent"
            r="45"
            cx="50"
            cy="50"
          />
          <circle
            className={`${color} transition-all duration-1000 ease-out`}
            strokeWidth="8"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            strokeLinecap="round"
            stroke="currentColor"
            fill="transparent"
            r="45"
            cx="50"
            cy="50"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-3xl font-black text-slate-100">{Math.round(score)}%</span>
          <span className={`text-[10px] font-bold uppercase tracking-wider ${color}`}>
            {label}
          </span>
        </div>
      </div>
      
      {/* Optional: Show document vs peak if localized */}
      {documentScore !== undefined && peakScore !== undefined && (
        <div className="w-full mt-4 flex justify-between text-xs px-2 border-t border-slate-800 pt-3">
          <div className="flex flex-col items-center">
            <span className="text-slate-500 font-semibold text-[9px] uppercase">Doc Avg</span>
            <span className="text-slate-300">{(documentScore * 100).toFixed(1)}%</span>
          </div>
          {localized && (
             <div className="flex flex-col items-center text-amber-400">
               <span className="font-semibold text-[9px] uppercase flex items-center gap-1">
                 <AlertTriangle size={10} /> Peak
               </span>
               <span className="font-bold">{(peakScore * 100).toFixed(1)}%</span>
             </div>
          )}
          {!localized && (
             <div className="flex flex-col items-center">
               <span className="text-slate-500 font-semibold text-[9px] uppercase">Peak</span>
               <span className="text-slate-300">{(peakScore * 100).toFixed(1)}%</span>
             </div>
          )}
        </div>
      )}
    </div>
  );
}
