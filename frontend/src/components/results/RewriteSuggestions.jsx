import React from "react";
import { Edit3, ArrowRight } from "lucide-react";

export const RewriteSuggestions = ({ paragraphs = [] }) => {
  // Find top 2 AI paragraphs
  const aiParagraphs = paragraphs
    .filter(p => p.ai_probability >= 60)
    .sort((a, b) => b.ai_probability - a.ai_probability)
    .slice(0, 2);

  if (aiParagraphs.length === 0) {
    return null;
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 mb-4">
        <Edit3 size={18} className="text-indigo-400" />
        <h3 className="text-sm font-semibold text-slate-200">Humanize Suggestions</h3>
      </div>
      <p className="text-xs text-slate-400 mb-4">
        The following paragraphs exhibit high AI probabilities. Consider rewriting them to introduce more natural variance and reduce structural predictability.
      </p>

      {aiParagraphs.map((p, idx) => (
        <div key={idx} className="bg-slate-900/50 p-4 rounded-xl border border-slate-800 space-y-3">
          <div className="flex justify-between items-start">
            <span className="text-[10px] uppercase font-bold text-slate-500">
              Paragraph #{p.paragraph_index + 1}
            </span>
            <span className="text-xs font-bold text-red-400">{p.ai_probability}% AI</span>
          </div>
          
          <div className="text-xs text-slate-300 italic border-l-2 border-slate-700 pl-3 py-1">
            "{p.text}"
          </div>
          
          <div className="bg-indigo-900/20 p-3 rounded-lg border border-indigo-500/20">
            <div className="text-[11px] font-semibold text-indigo-300 flex items-center gap-2 mb-2">
              <ArrowRight size={12} /> Suggestion
            </div>
            <ul className="list-disc pl-4 text-[11px] text-slate-400 space-y-1">
              <li>Break uniform sentence lengths. Use a mix of very short (3-5 words) and long complex sentences.</li>
              <li>Replace common AI transitions (e.g., "Furthermore", "In conclusion") with natural narrative flow.</li>
              <li>Inject personal perspective or specific domain examples to increase vocabulary diversity.</li>
              <li>Remove repetitive list structures if present.</li>
            </ul>
          </div>
        </div>
      ))}
    </div>
  );
};

export default RewriteSuggestions;
