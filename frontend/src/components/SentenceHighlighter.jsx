import React, { useState } from "react";
import { Info } from "lucide-react";

export default function SentenceHighlighter({ sentences = [] }) {
  const [activeSentence, setActiveSentence] = useState(null);

  if (sentences.length === 0) {
    return <p className="text-slate-500 text-sm">No sentence level analysis available.</p>;
  }

  const getHighlightClasses = (riskLevel) => {
    switch (riskLevel) {
      case "high":
        return "bg-red-500/15 hover:bg-red-500/25 text-red-200 border-b-2 border-red-500/40 cursor-help";
      case "medium":
        return "bg-amber-500/10 hover:bg-amber-500/20 text-amber-200 border-b-2 border-amber-500/30 cursor-help";
      default:
        return "hover:bg-slate-800/40 text-slate-350 cursor-pointer";
    }
  };

  return (
    <div className="space-y-4">
      {/* Interactive Tooltip Card */}
      {activeSentence && (
        <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-4 flex gap-3 animate-fade-in">
          <div className="text-indigo-400 mt-0.5">
            <Info size={16} />
          </div>
          <div>
            <div className="text-xs font-semibold text-slate-300">
              Sentence Analytics
            </div>
            <div className="text-xs text-slate-400 mt-1">
              Risk:{" "}
              <span
                className={`font-semibold capitalize ${
                  activeSentence.risk_level === "high"
                    ? "text-red-400"
                    : activeSentence.risk_level === "medium"
                    ? "text-amber-400"
                    : "text-emerald-400"
                }`}
              >
                {activeSentence.risk_level} Risk
              </span>{" "}
              • AI Probability:{" "}
              <span className="font-semibold text-slate-200">
                {activeSentence.ai_probability}%
              </span>
            </div>
            <div className="text-[11px] text-slate-500 mt-2 font-mono">
              Findings: {activeSentence.reasons.join(", ")}
            </div>
          </div>
        </div>
      )}

      {/* Text block */}
      <div className="bg-slate-950/40 p-6 rounded-2xl border border-slate-800/80 leading-relaxed text-sm md:text-base text-slate-300 shadow-inner">
        {sentences.map((item, idx) => {
          const highlightClass = getHighlightClasses(item.risk_level);
          
          return (
            <span
              key={idx}
              onMouseEnter={() => setActiveSentence(item)}
              onMouseLeave={() => setActiveSentence(null)}
              className={`${highlightClass} px-1 py-0.5 rounded transition-all duration-200 inline`}
            >
              {item.sentence}{" "}
            </span>
          );
        })}
      </div>
    </div>
  );
}
export { SentenceHighlighter };
