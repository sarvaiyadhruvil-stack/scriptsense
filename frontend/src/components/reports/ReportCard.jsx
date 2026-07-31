import React from "react";
import { FileText, Calendar, ShieldCheck, Download } from "lucide-react";
import { formatDate } from "../../utils/formatters";
import { getRiskColor } from "../../utils/riskColors";
import { DownloadButton } from "./DownloadButton";

export const ReportCard = ({ submission }) => {
  const colors = getRiskColor(submission.ai_probability);

  return (
    <div className="bg-slate-900/60 backdrop-blur-md rounded-2xl p-6 border border-slate-800/80 shadow-xl hover:border-slate-700/50 transition-all duration-300">
      <div className="flex justify-between items-start gap-4 mb-4">
        <div className="p-3 bg-indigo-600/10 text-indigo-400 rounded-xl">
          <FileText size={24} />
        </div>
        
        <div className={`px-3 py-1 rounded-full border text-xs font-semibold ${colors.bg} ${colors.text} ${colors.border}`}>
          {submission.ai_probability}% AI Probability
        </div>
      </div>
      
      <h3 className="text-slate-100 font-bold text-base md:text-lg mb-2 truncate">
        {submission.file_name}
      </h3>
      
      <div className="space-y-2 mt-4 text-xs text-slate-400">
        <div className="flex items-center gap-2">
          <Calendar size={14} className="text-slate-500" />
          <span>Analyzed on {formatDate(submission.created_at)}</span>
        </div>
        <div className="flex items-center gap-2">
          <ShieldCheck size={14} className="text-slate-500" />
          <span>Confidence: {submission.confidence_level}</span>
        </div>
      </div>
      
      <div className="mt-6 pt-4 border-t border-slate-800/60 flex gap-3">
        <DownloadButton submissionId={submission.submission_id || submission.id} type="pdf" />
        <DownloadButton submissionId={submission.submission_id || submission.id} type="docx" />
      </div>
    </div>
  );
};
export default ReportCard;
