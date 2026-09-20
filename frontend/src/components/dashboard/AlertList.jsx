import React from "react";
import { AlertTriangle, ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";
import { formatDate } from "../../utils/formatters";

export const AlertList = ({ alerts = [], isTeacher = false }) => {
  if (alerts.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-slate-500">
        <p className="text-sm">No recent high risk alerts detected.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {alerts.map((alert) => (
        <div
          key={alert.id}
          className="flex items-center justify-between p-4 bg-red-500/5 border border-red-500/15 rounded-xl hover:bg-red-500/10 transition-colors"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 bg-red-500/20 text-red-400 rounded-lg">
              <AlertTriangle size={18} />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-200">
                {alert.file_name}
              </div>
              <div className="text-xs text-slate-400 mt-0.5">
                {isTeacher && alert.student_name ? `${alert.student_name} • ` : ""}
                AI Probability: <span className="text-red-400 font-medium">{alert.ai_probability}%</span>
              </div>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500">{formatDate(alert.created_at)}</span>
            <Link
              to={isTeacher ? `/teacher/result/${alert.id}` : `/dashboard/result/${alert.id}`}
              className="p-1 hover:bg-slate-800 text-slate-400 hover:text-slate-200 rounded-lg transition-colors cursor-pointer"
            >
              <ChevronRight size={16} />
            </Link>
          </div>
        </div>
      ))}
    </div>
  );
};
