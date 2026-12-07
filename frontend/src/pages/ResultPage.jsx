import React, { useEffect, useState } from "react";
import { useParams, useLocation, Link } from "react-router-dom";
import axiosInstance from "../api/axios";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { ClassProbabilities, CLASS_META } from "../components/results/ClassProbabilities";
import { SegmentedText } from "../components/results/SegmentedText";
import { ArrowLeft, ShieldCheck, HelpCircle, AlertTriangle, XCircle, Info } from "lucide-react";

const OP_LABEL = { "fpr_0.01": "1% false-positive target", "fpr_0.05": "5% false-positive target" };

export default function ResultPage() {
  const { id } = useParams();
  const location = useLocation();
  const initial = location.state || null;
  const [document, setDocument] = useState(initial?.document || null);
  const [report, setReport] = useState(initial?.report || null);
  const [isLoading, setIsLoading] = useState(!(initial?.document?.text && initial?.report));
  const [error, setError] = useState(null);

  useEffect(() => {
    const haveText = Boolean(document?.text);
    const haveReport = Boolean(report);
    if (haveText && haveReport) return;
    (async () => {
      setIsLoading(true);
      setError(null);
      try {
        const [docRes, repRes] = await Promise.all([
          haveText ? Promise.resolve({ data: document }) : axiosInstance.get(`/api/v2/documents/${id}`),
          haveReport ? Promise.resolve({ data: report }) : axiosInstance.get(`/api/v2/documents/${id}/ai-analysis`),
        ]);
        setDocument(docRes.data);
        setReport(repRes.data);
      } catch (err) {
        setError(
          err.response?.status === 404
            ? "No analysis was found for this document. It may have been deleted or never analyzed."
            : "Failed to retrieve the analysis report."
        );
      } finally {
        setIsLoading(false);
      }
    })();
  }, [id]);

  if (isLoading) {
    return <div className="h-[70vh] flex items-center justify-center"><Spinner size="lg" /></div>;
  }
  if (error || !report) {
    return (
      <div className="space-y-6 max-w-2xl mx-auto py-10">
        <div className="p-4 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-sm text-center">
          {error || "An unexpected error occurred retrieving the analysis."}
        </div>
        <div className="text-center"><Link to="/dashboard"><Button>Back to dashboard</Button></Link></div>
      </div>
    );
  }

  const status = report.status;
  const cls = report.document_class;
  const isRealClass = cls && cls !== "uncertain" && CLASS_META[cls];
  const probs = report.class_probabilities;
  const predicted = isRealClass ? cls : null;
  const excludedTotal = Object.values(report.excluded_word_counts || {}).reduce((a, b) => a + b, 0);

  let banner;
  if (status === "failed") {
    banner = { icon: XCircle, color: "rose", title: "Analysis failed",
      body: `The model could not analyze this document${report.error ? ` (${report.error})` : ""}.` };
  } else if (status === "insufficient_evidence") {
    banner = { icon: HelpCircle, color: "amber", title: "Insufficient evidence",
      body: `There is too little eligible prose to produce a reliable estimate (${report.eligible_word_count ?? 0} eligible words). The model abstains rather than guessing.` };
  } else if (!isRealClass) {
    banner = { icon: AlertTriangle, color: "amber", title: "Uncertain",
      body: "The calibrated confidence did not clear the operating point, so no confident class is assigned. This is the model abstaining to avoid a false flag." };
  } else {
    const meta = CLASS_META[cls];
    banner = { icon: cls === "human_only" ? ShieldCheck : AlertTriangle,
      color: cls === "human_only" ? "emerald" : cls === "ai_generated" ? "rose" : "amber",
      title: `Estimated origin: ${meta.label}`,
      body: "This is a calibrated, probabilistic estimate of text origin — not proof of authorship or misconduct." };
  }
  const C = {
    rose: "bg-rose-50 border-rose-200 text-rose-800",
    amber: "bg-amber-50 border-amber-200 text-amber-800",
    emerald: "bg-emerald-50 border-emerald-200 text-emerald-800",
  }[banner.color];
  const BannerIcon = banner.icon;

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      <div className="flex items-center gap-3">
        <Link to="/dashboard">
          <button className="p-2 rounded-xl text-slate-500 hover:bg-slate-100 hover:text-slate-700 transition-colors cursor-pointer">
            <ArrowLeft size={18} />
          </button>
        </Link>
        <div className="min-w-0">
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">AI-writing report</h2>
          <p className="text-xs text-slate-500 mt-0.5 truncate">
            {document?.filename || "Document"} · model <span className="font-mono">{report.model_version}</span>
          </p>
        </div>
      </div>

      <div className={`flex gap-3 p-4 border rounded-2xl ${C}`}>
        <BannerIcon size={20} className="flex-shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold block">{banner.title}</span>
          <span className="text-sm opacity-90">{banner.body}</span>
        </div>
      </div>

      {status === "complete" && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <Card title="Origin probabilities" subtitle="Calibrated over the four classes" className="md:col-span-2">
            <ClassProbabilities probabilities={probs} predicted={predicted} />
          </Card>
          <Card title="Analysis facts" subtitle="What was analysed">
            <dl className="space-y-2.5 text-sm">
              <Fact k="Eligible prose" v={`${report.eligible_word_count ?? 0} words`} />
              <Fact k="Analysed" v={`${report.analyzed_word_count ?? 0} words`} />
              <Fact k="Excluded" v={`${excludedTotal} words`} />
              <Fact k="Operating point" v={OP_LABEL[report.operating_point] || report.operating_point || "—"} />
              <Fact k="Flag threshold" v={report.threshold != null ? report.threshold.toFixed(3) : "—"} />
            </dl>
          </Card>
        </div>
      )}

      {report.limitations && report.limitations.length > 0 && (
        <Card title="Limitations" subtitle="Read every result with these in mind">
          <ul className="space-y-2 text-sm text-slate-600">
            {report.limitations.map((lim, i) => (
              <li key={i} className="flex gap-2">
                <Info size={15} className="flex-shrink-0 mt-0.5 text-slate-400" />
                <span>{lim}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {status === "complete" && document?.text && (
        <Card title="Flagged passages" subtitle="Model-flagged spans mapped back onto the document">
          <SegmentedText text={document.text} segments={report.segments} />
        </Card>
      )}
    </div>
  );
}

function Fact({ k, v }) {
  return (
    <div className="flex justify-between items-center gap-3 border-b border-slate-100 pb-2 last:border-0">
      <dt className="text-xs text-slate-500">{k}</dt>
      <dd className="text-slate-900 font-semibold text-sm text-right">{v}</dd>
    </div>
  );
}

export { ResultPage };
