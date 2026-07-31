import React from "react";
import { X, Activity, BarChart2 } from "lucide-react";
import { Modal } from "../common/Modal";

export function SignalBreakdown({ paragraph, onClose }) {
  if (!paragraph) return null;
  
  const { signals, explanation, ai_probability } = paragraph;

  return (
    <Modal isOpen={true} onClose={onClose} title={`Paragraph Analysis (${ai_probability}% AI)`}>
      <div className="space-y-6 max-h-[70vh] overflow-y-auto p-1">
        
        <div className="p-3 bg-slate-900/50 rounded-lg text-sm text-slate-300 italic border border-slate-800">
          "{paragraph.text}"
        </div>

        {!signals ? (
          <div className="text-sm text-slate-500">No detailed signals available for this paragraph.</div>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            {/* Raw signals display */}
            <div className="col-span-2 text-xs font-bold text-slate-400 uppercase border-b border-slate-800 pb-1 mb-2">
              Raw Extracted Signals
            </div>
            
            <StatBox label="Transformer" val={signals.s_transformer} />
            <StatBox label="DeBERTa Agreement" val={signals.agreement} />
            <StatBox label="Norm. Perplexity" val={signals.s_perplexity} />
            <StatBox label="Burstiness" val={signals.burstiness} raw={true} />
            <StatBox label="Heuristics" val={signals.s_heuristic} />
            <StatBox label="Citations" val={signals.citation_score} />
          </div>
        )}

        {explanation && explanation.top_features && (
           <div className="space-y-3 pt-4 border-t border-slate-800">
             <div className="text-xs font-bold text-slate-400 uppercase border-b border-slate-800 pb-1 mb-2">
              SHAP Contributions (Local)
            </div>
             {explanation.top_features.map((feat, idx) => (
                <div key={idx} className="flex justify-between items-center text-xs">
                  <span className="text-slate-300">{feat.label}</span>
                  <span className={`font-mono ${feat.shap_value > 0 ? 'text-red-400' : 'text-emerald-400'}`}>
                    {feat.shap_value > 0 ? '+' : ''}{feat.shap_value.toFixed(3)}
                  </span>
                </div>
             ))}
           </div>
        )}
      </div>
    </Modal>
  );
}

function StatBox({ label, val, raw=false }) {
  if (val === undefined || val === null) {
    return (
      <div className="bg-slate-950/30 p-2 rounded border border-slate-850">
        <div className="text-[9px] text-slate-500 uppercase font-bold">{label}</div>
        <div className="text-sm text-slate-600 font-mono">N/A</div>
      </div>
    );
  }
  
  const displayVal = raw ? val.toFixed(2) : `${(val * 100).toFixed(1)}%`;
  let color = "text-slate-300";
  if (!raw) {
    if (val > 0.7) color = "text-red-400";
    else if (val < 0.3) color = "text-emerald-400";
    else color = "text-amber-400";
  }

  return (
    <div className="bg-slate-950/30 p-2 rounded border border-slate-850">
      <div className="text-[9px] text-slate-500 uppercase font-bold">{label}</div>
      <div className={`text-sm font-mono font-bold ${color}`}>{displayVal}</div>
    </div>
  );
}
