import React from "react";
import { CLASS_META } from "./ClassProbabilities";

// Highlight colour per predicted class for a flagged span (light theme).
const SPAN_STYLE = {
  ai_generated: "bg-rose-100 border-b-2 border-rose-400",
  ai_paraphrased_or_refined: "bg-amber-100 border-b-2 border-amber-400",
  mixed_or_ai_assisted: "bg-violet-100 border-b-2 border-violet-400",
  human_only: "bg-emerald-100 border-b-2 border-emerald-300",
};

/**
 * Renders `text` with the model's FLAGGED segments highlighted by character offset.
 * Only flagged spans are highlighted; overlapping flagged spans are clipped.
 */
export function SegmentedText({ text, segments }) {
  if (!text) {
    return <p className="text-sm text-slate-400 italic">Document text is not available for display.</p>;
  }
  const flagged = (segments || [])
    .filter((s) => s.flagged && Number.isInteger(s.start) && Number.isInteger(s.end) && s.end > s.start)
    .sort((a, b) => a.start - b.start);

  if (flagged.length === 0) {
    return (
      <div>
        <p className="text-xs text-slate-500 mb-3">
          No individual passages cleared the flagging threshold. The full text is shown below.
        </p>
        <div className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700 max-h-[30rem] overflow-y-auto bg-slate-50 border border-slate-200 rounded-xl p-4">
          {text}
        </div>
      </div>
    );
  }

  const parts = [];
  let cursor = 0;
  flagged.forEach((s, i) => {
    const start = Math.max(s.start, cursor);
    if (start >= s.end) return;
    if (start > cursor) parts.push(<span key={`p${i}`}>{text.slice(cursor, start)}</span>);
    const meta = CLASS_META[s.predicted_class] || CLASS_META.uncertain;
    const style = SPAN_STYLE[s.predicted_class] || "bg-slate-100 border-b-2 border-slate-400";
    parts.push(
      <mark key={`h${i}`} className={`rounded px-0.5 text-slate-900 ${style}`}
        title={`${meta.label} · AI signal ${(s.ai_signal ?? 0).toFixed(3)} (threshold ${(s.threshold ?? 0).toFixed(3)})`}>
        {text.slice(start, s.end)}
      </mark>
    );
    cursor = s.end;
  });
  if (cursor < text.length) parts.push(<span key="tail">{text.slice(cursor)}</span>);

  return (
    <div>
      <p className="text-xs text-slate-500 mb-3">
        Highlighted passages were flagged by the calibrated model at its operating point. Hover a span for its
        class and signal. Highlighting is a probabilistic indicator, not proof.
      </p>
      <div className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700 max-h-[30rem] overflow-y-auto bg-slate-50 border border-slate-200 rounded-xl p-4">
        {parts}
      </div>
    </div>
  );
}

export default SegmentedText;
