import React from "react";

// The four ScriptSense origin classes, in report order. Shared across the result UI.
export const CLASS_META = {
  human_only: { label: "Human only", bar: "bg-emerald-500", text: "text-emerald-700" },
  ai_generated: { label: "AI-generated", bar: "bg-rose-500", text: "text-rose-700" },
  ai_paraphrased_or_refined: { label: "AI paraphrased / refined", bar: "bg-amber-500", text: "text-amber-700" },
  mixed_or_ai_assisted: { label: "Mixed / AI-assisted", bar: "bg-violet-500", text: "text-violet-700" },
  uncertain: { label: "Uncertain", bar: "bg-slate-400", text: "text-slate-600" },
};

const ORDER = ["human_only", "ai_generated", "ai_paraphrased_or_refined", "mixed_or_ai_assisted"];

export function ClassProbabilities({ probabilities, predicted }) {
  if (!probabilities || Object.keys(probabilities).length === 0) {
    return <p className="text-sm text-slate-400 italic">No class probabilities are available for this report.</p>;
  }
  return (
    <div className="space-y-3.5">
      {ORDER.map((key) => {
        const p = probabilities[key] ?? 0;
        const meta = CLASS_META[key];
        const isPred = predicted === key;
        return (
          <div key={key}>
            <div className="flex justify-between items-center text-xs mb-1">
              <span className={`font-medium ${isPred ? meta.text : "text-slate-600"}`}>
                {meta.label}
                {isPred && <span className="ml-2 text-[10px] font-semibold uppercase tracking-wide">predicted</span>}
              </span>
              <span className={`font-mono tabular-nums ${isPred ? meta.text : "text-slate-400"}`}>
                {(p * 100).toFixed(1)}%
              </span>
            </div>
            <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
              <div className={`${meta.bar} h-2 rounded-full transition-all duration-500`}
                style={{ width: `${Math.max(p * 100, 0)}%`, opacity: isPred ? 1 : 0.55 }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default ClassProbabilities;
