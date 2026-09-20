import React, { useState } from "react";
import { SignalBreakdown } from "./SignalBreakdown";

export function HeatmapView({ paragraphs }) {
  const [selectedPara, setSelectedPara] = useState(null);

  if (!paragraphs || paragraphs.length === 0) return null;

  return (
    <div>
      <div className="flex flex-col gap-2">
        {paragraphs.map((p, idx) => {
          let bgColor = "bg-slate-900/40 border-slate-800 text-slate-300"; // Low risk
          let scoreColor = "text-emerald-400";
          
          if (p.ai_probability >= 70) {
            bgColor = "bg-red-950/30 border-red-900/50 text-slate-200";
            scoreColor = "text-red-400";
          } else if (p.ai_probability >= 40) {
            bgColor = "bg-amber-950/20 border-amber-900/30 text-slate-300";
            scoreColor = "text-amber-400";
          }

          return (
            <div 
              key={idx} 
              onClick={() => setSelectedPara(p)}
              className={`p-4 rounded-xl border ${bgColor} hover:brightness-125 cursor-pointer transition-all flex gap-4`}
            >
              <div className="flex-shrink-0 w-12 text-center">
                <div className={`text-xs font-black ${scoreColor}`}>
                  {Math.round(p.ai_probability)}%
                </div>
                <div className="text-[9px] text-slate-500 mt-1 font-semibold">AI</div>
              </div>
              <p className="text-sm leading-relaxed text-justify w-full">
                {p.text}
              </p>
            </div>
          );
        })}
      </div>

      <div className="mt-4 flex gap-4 text-[10px] font-semibold text-slate-500 justify-center">
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 rounded bg-red-950/50 border border-red-900" /> High Risk (≥70%)
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 rounded bg-amber-950/30 border border-amber-900" /> Medium Risk (40-69%)
        </div>
        <div className="flex items-center gap-1">
          <div className="w-3 h-3 rounded bg-slate-900/50 border border-slate-800" /> Low Risk (≤39%)
        </div>
      </div>

      {/* Signal Drawer / Modal */}
      {selectedPara && (
        <SignalBreakdown 
          paragraph={selectedPara} 
          onClose={() => setSelectedPara(null)} 
        />
      )}
    </div>
  );
}
