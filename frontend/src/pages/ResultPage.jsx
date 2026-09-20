import React, { useEffect, useState } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import axiosInstance from "../api/axios";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { ScoreGauge } from "../components/results/ScoreGauge";
import { ExplainPanel } from "../components/results/ExplainPanel";
import { HeatmapView } from "../components/results/HeatmapView";
import { RewriteSuggestions } from "../components/results/RewriteSuggestions";
import { SentenceHighlighter } from "../components/SentenceHighlighter";
import { DownloadButton } from "../components/reports/DownloadButton";
import { ArrowLeft, RefreshCw, FileText, AlertOctagon, HelpCircle, Edit3, Shield, Zap, AlertTriangle } from "lucide-react";

export default function ResultPage() {
  const { id } = useParams();
  const location = useLocation();
  const [result, setResult] = useState(location.state || null);
  const [isLoading, setIsLoading] = useState(!location.state);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!result) {
      fetchAnalysisResult();
    }
  }, [id]);

  const fetchAnalysisResult = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await axiosInstance.get(`/api/uploads/${id}`);
      setResult(response.data);
    } catch (err) {
      console.error(err);
      setError("Failed to retrieve analysis details. Verify if the report exists.");
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="h-[80vh] flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  if (error || !result) {
    return (
      <div className="space-y-6 max-w-2xl mx-auto py-10">
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs text-center">
          {error || "An unexpected error occurred retrieving analysis."}
        </div>
        <div className="text-center">
          <Link to="/dashboard">
            <Button>Back to Hub</Button>
          </Link>
        </div>
      </div>
    );
  }

  const {
    file_name,
    ai_probability,
    human_probability,
    confidence_level,
    reliability_score,
    explanations,
    prompt_leakage_flags,
    sentence_analysis,
    heatmap_data,
    model_scores,
    mixed_label,
    citation_risk,
    tier,
    localized_flag,
    document_score,
    peak_score,
    xai
  } = result;

  const renderTierBadge = () => {
    if (!tier) return null;
    if (tier === 1) return <span className="px-2 py-1 bg-indigo-500/20 text-indigo-400 text-[10px] font-bold rounded flex items-center gap-1"><Shield size={10} /> TIER 1 (Full Ensemble)</span>;
    if (tier === 2) return <span className="px-2 py-1 bg-amber-500/20 text-amber-400 text-[10px] font-bold rounded flex items-center gap-1"><Zap size={10} /> TIER 2 (Reduced)</span>;
    return <span className="px-2 py-1 bg-slate-500/20 text-slate-400 text-[10px] font-bold rounded flex items-center gap-1"><AlertTriangle size={10} /> TIER 3 (Heuristic Fallback)</span>;
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      
      {/* Title & Metadata */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div className="flex items-center gap-3">
          <Link to="/dashboard">
            <button className="p-2 bg-slate-900 border border-slate-805 hover:bg-slate-800 rounded-xl text-slate-400 hover:text-slate-200 cursor-pointer">
              <ArrowLeft size={16} />
            </button>
          </Link>
          <div>
            <div className="flex items-center gap-3">
              <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
                Analysis Inspector
              </h2>
              {renderTierBadge()}
            </div>
            <p className="text-xs text-slate-400 mt-1 max-w-md truncate">
              Inspecting scan: {file_name}
            </p>
          </div>
        </div>
        
        {/* Reports Download Button */}
        <div className="flex gap-2">
          <DownloadButton submissionId={id} type="pdf" />
          <DownloadButton submissionId={id} type="docx" />
        </div>
      </div>

      {/* Critical Leakage Warning Banner */}
      {prompt_leakage_flags && prompt_leakage_flags.length > 0 && (
        <div className="flex gap-3 p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs md:text-sm animate-pulse">
          <AlertOctagon size={20} className="flex-shrink-0" />
          <div>
            <span className="font-bold">Prompt Leakage Identified:</span> The file contains conversational AI artifacts (e.g. "{prompt_leakage_flags.join(", ")}"). This is a strong indicator of automated text origin.
          </div>
        </div>
      )}

      {/* Localized Flag Warning Banner */}
      {localized_flag && (
        <div className="flex gap-3 p-4 bg-amber-500/10 border border-amber-500/20 text-amber-400 rounded-xl text-xs md:text-sm">
          <AlertTriangle size={20} className="flex-shrink-0" />
          <div>
            <span className="font-bold">Localized AI Detected:</span> Overall document score is low, but specific paragraphs spiked (Peak: {(peak_score * 100).toFixed(1)}%). This strongly suggests human-written text with AI-assisted insertions.
          </div>
        </div>
      )}

      {/* Core Score & Explain Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        
        {/* Circle Score Gauge */}
        <Card title="Authenticity Gauge" subtitle="Probability scale calculations">
          <ScoreGauge 
            score={ai_probability} 
            documentScore={document_score} 
            peakScore={peak_score} 
            localized={localized_flag} 
          />
          
          {/* Metadata attributes */}
          <div className="grid grid-cols-2 gap-4 mt-6 pt-6 border-t border-slate-800 text-center text-xs">
            <div className="bg-slate-950/30 p-3 rounded-xl border border-slate-850">
              <span className="text-slate-500 block uppercase font-bold text-[9px] mb-1">
                Confidence
              </span>
              <span className="font-bold text-slate-200 text-sm">{confidence_level}</span>
            </div>
            <div className="bg-slate-950/30 p-3 rounded-xl border border-slate-850">
              <span className="text-slate-500 block uppercase font-bold text-[9px] mb-1">
                Reliability
              </span>
              <span className="font-bold text-slate-200 text-sm">{reliability_score}/100</span>
            </div>
          </div>
          
          {/* Mixed Label */}
          {mixed_label && (
            <div className="mt-4 pt-4 border-t border-slate-800 text-center">
               <span className="text-slate-500 block uppercase font-bold text-[10px] mb-1">
                Document Classification
              </span>
              <span className={`font-bold text-sm ${mixed_label === 'Fully Human' ? 'text-emerald-400' : mixed_label === 'Likely AI-Generated' ? 'text-red-400' : 'text-amber-400'}`}>
                {mixed_label}
              </span>
            </div>
          )}
        </Card>

        {/* Explain findings panel (Replaces old Classifier Consensus block) */}
        <Card title="XAI Feature Contributions" subtitle="SHAP values explaining the meta-classifier decision" className="md:col-span-2">
          <ExplainPanel explanations={explanations} xai={xai} />
        </Card>

      </div>

      {/* Paragraph level Heatmap mapping */}
      {heatmap_data && heatmap_data.length > 0 && (
        <Card title="Paragraph Analysis Heatmap" subtitle="Linguistic style anomalies identified at paragraph level. Click for breakdown.">
          <HeatmapView paragraphs={heatmap_data} />
        </Card>
      )}

      {/* Sentence level Highlighter mapping (Legacy fallback) */}
      {sentence_analysis && sentence_analysis.length > 0 && (
        <Card title="Linguistic Sentence breakdown" subtitle="Inspecting individual sentence-level writing risk indexes">
          <SentenceHighlighter sentences={sentence_analysis} />
        </Card>
      )}
      
      {/* Rewrite Suggestions & Citations Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {heatmap_data && heatmap_data.length > 0 && (
          <Card title="AI Humanizer Engine" subtitle="Actionable rewrite recommendations">
            <RewriteSuggestions paragraphs={heatmap_data} />
          </Card>
        )}
        
        {citation_risk && (
          <Card title="Citation Risk Inspector" subtitle="Structural analysis of academic references">
            <div className="space-y-4">
              <div className="flex justify-between items-center bg-slate-900/50 p-3 rounded-lg border border-slate-800">
                <span className="text-xs font-bold text-slate-400 uppercase">Formatting Risk Score</span>
                <span className={`font-bold ${citation_risk.citation_risk_score > 50 ? 'text-amber-400' : 'text-emerald-400'}`}>
                  {citation_risk.citation_risk_score}/100
                </span>
              </div>
              {citation_risk.citation_flags && citation_risk.citation_flags.length > 0 ? (
                <ul className="space-y-2 text-xs text-slate-300">
                  {citation_risk.citation_flags.map((flag, idx) => (
                    <li key={idx} className="flex gap-2">
                      <span className="text-slate-500">•</span>
                      <span>{flag}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-xs text-slate-500 italic">No structural citation issues detected.</p>
              )}
            </div>
          </Card>
        )}
      </div>
      
    </div>
  );
}
export { ResultPage };
