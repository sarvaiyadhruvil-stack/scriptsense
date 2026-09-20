import React from "react";
import { Activity, ArrowRight, BrainCircuit, Hash } from "lucide-react";

export function ExplainPanel({ explanations, xai }) {
  if (!xai || !xai.top_features) {
    // Legacy fallback
    return (
      <div className="space-y-3">
        {explanations?.map((exp, i) => (
          <div key={i} className="flex gap-3 text-sm text-slate-300 bg-slate-900/50 p-3 rounded-lg border border-slate-800">
            <div className="mt-1 text-indigo-400">
              <ArrowRight size={16} />
            </div>
            <p className="leading-relaxed">{exp}</p>
          </div>
        ))}
      </div>
    );
  }

  // New XAI display
  const maxAbsShap = Math.max(...xai.top_features.map(f => Math.abs(f.shap_value)));

  return (
    <div className="space-y-6">
      
      {/* SHAP Bar Chart */}
      <div className="space-y-4">
        <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2">
          <BrainCircuit size={14} /> Influence on AI Probability
        </h4>
        
        <div className="space-y-3">
          {xai.top_features.map((feat, idx) => {
            const isAI = feat.shap_value > 0;
            const widthPct = (Math.abs(feat.shap_value) / maxAbsShap) * 100;
            
            return (
              <div key={idx} className="relative flex items-center">
                {/* Label */}
                <div className="w-1/3 text-xs text-slate-300 truncate pr-2 text-right">
                  {feat.label}
                </div>
                
                {/* Center axis */}
                <div className="w-[2px] h-6 bg-slate-700 mx-2 z-10" />
                
                {/* Bars wrapper */}
                <div className="w-2/3 flex items-center relative">
                  {isAI ? (
                    // AI (Right side / Red-ish)
                    <div className="w-1/2 flex items-center">
                      <div 
                        className="h-5 bg-red-500/80 rounded-r border border-red-400"
                        style={{ width: `${widthPct}%` }}
                      />
                      <span className="text-[10px] text-red-400 ml-2">+{feat.contribution_pct}%</span>
                    </div>
                  ) : (
                    // Human (Left side / Green-ish) - we absolute position it to go left of center
                    <div className="absolute left-0 h-5 w-1/2 flex justify-end items-center -ml-[50%]">
                      <span className="text-[10px] text-emerald-400 mr-2">-{feat.contribution_pct}%</span>
                      <div 
                        className="h-5 bg-emerald-500/80 rounded-l border border-emerald-400"
                        style={{ width: `${widthPct}%` }}
                      />
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
        <div className="flex justify-between text-[10px] text-slate-500 font-bold uppercase mt-2 w-2/3 ml-auto px-4">
          <span>← Pushes to Human</span>
          <span>Pushes to AI →</span>
        </div>
      </div>

      {/* Text summary */}
      {explanations && explanations.length > 0 && (
        <div className="pt-4 border-t border-slate-800 space-y-2">
           <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-2 mb-3">
            <Hash size={14} /> Narrative Summary
          </h4>
          {explanations.map((exp, i) => (
            <div key={i} className="flex gap-3 text-xs text-slate-300 bg-slate-900/30 p-2 rounded border border-slate-800/50">
              <span className="text-indigo-500 font-bold opacity-50">{i+1}.</span>
              <p>{exp.replace('• ', '')}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
