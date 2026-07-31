import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Users, FileStack, ShieldAlert, Sparkles, BarChart } from "lucide-react";
import axiosInstance from "../api/axios";
import StatCard from "../components/StatCard";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { RiskPieChart } from "../components/charts/RiskPieChart";
import { AlertList } from "../components/dashboard/AlertList";
import Badge from "../components/common/Badge";
import { formatDate } from "../utils/formatters";
import { AlertOctagon } from "lucide-react";

export default function TeacherDashboard() {
  const [stats, setStats] = useState(null);
  const [submissions, setSubmissions] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchTeacherData();
  }, []);

  const fetchTeacherData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [statsRes, subsRes] = await Promise.all([
        axiosInstance.get("/api/teacher/dashboard"),
        axiosInstance.get("/api/teacher/submissions")
      ]);
      setStats(statsRes.data);
      setSubmissions(subsRes.data);
    } catch (err) {
      console.error(err);
      setError("Failed to load classroom analytics. Please verify your token permission.");
    } finally {
      setIsLoading(false);
    }
  };

  const highRiskAlerts = submissions
    .filter((s) => s.ai_probability >= 70.0)
    .slice(0, 3)
    .map((s) => ({
      id: s.id,
      file_name: s.file_name,
      ai_probability: s.ai_probability,
      student_name: s.student_name,
      created_at: s.created_at
    }));

  if (isLoading) {
    return (
      <div className="h-[80vh] flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      
      {/* Header */}
      <div>
        <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
          Classroom Intelligence Portal
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Review school-wide submissions, inspect linguistic risk levels, and audit student style deviations.
        </p>
      </div>

      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs">
          {error}
        </div>
      )}

      {/* Stats row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <StatCard
          title="Total Submissions"
          value={stats?.total_submissions || 0}
          icon={<FileStack size={20} />}
          color="bg-indigo-600 shadow-indigo-600/20 shadow-md"
        />
        <StatCard
          title="Average AI Score"
          value={`${stats?.average_ai_probability?.toFixed(1) || 0}%`}
          icon={<Sparkles size={20} />}
          color="bg-purple-600 shadow-purple-600/20 shadow-md"
        />
        <StatCard
          title="High Risk Submissions"
          value={stats?.high_risk_submissions_count || 0}
          icon={<ShieldAlert size={20} />}
          color="bg-red-600 shadow-red-600/20 shadow-md"
        />
      </div>

      {/* Visual Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Risk Pie Chart */}
        <div>
          <Card title="Risk Profiles Distribution" subtitle="Low vs Med vs High AI probability slices">
            <RiskPieChart submissions={submissions} />
          </Card>
        </div>

        {/* Live Alerts Feed */}
        <div className="lg:col-span-2">
          <Card title="Active High Risk Alerts" subtitle="Recent submissions requiring linguistic oversight">
            <AlertList alerts={highRiskAlerts} isTeacher={true} />
          </Card>
        </div>

      </div>

      {/* Smart Teacher Insights (Part 17) */}
      {stats?.insights && stats.insights.length > 0 && (
        <Card title="Smart Classroom Insights" subtitle="Automated pattern detection across all student records">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {stats.insights.map((insight, idx) => (
              <div key={idx} className="bg-slate-900/50 p-4 rounded-xl border border-slate-800 flex gap-3 items-start">
                {insight.type === "high_risk_student" ? (
                  <Users size={18} className="text-amber-400 mt-0.5" />
                ) : (
                  <AlertOctagon size={18} className="text-red-400 mt-0.5" />
                )}
                <div>
                  <div className="text-xs font-bold text-slate-300 capitalize mb-1">
                    {insight.type.replace('_', ' ')}
                  </div>
                  <div className="text-xs text-slate-400">
                    {insight.message}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Submission Table */}
      <Card title="Student Submission Records" subtitle="Overview of all student submissions across the classroom">
        {submissions.length === 0 ? (
          <div className="text-center py-12 text-slate-500">
            <p className="text-sm">No submissions recorded in the database.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs md:text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                  <th className="py-4 px-2">Student Name</th>
                  <th className="py-4 px-2">Document</th>
                  <th className="py-4 px-2">Scan Date</th>
                  <th className="py-4 px-2">Risk Rating</th>
                  <th className="py-4 px-2">AI Score</th>
                  <th className="py-4 px-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-850 text-slate-350">
                {submissions.map((sub) => {
                  const isHigh = sub.ai_probability >= 70;
                  const isMed = sub.ai_probability >= 40 && sub.ai_probability < 70;
                  const badgeVariant = isHigh ? "danger" : isMed ? "warning" : "success";

                  return (
                    <tr key={sub.id} className="hover:bg-slate-900/35 transition-colors">
                      <td className="py-4 px-2">
                        {/* We use user_id or similar. In summaries, user_id is the key or we can query student detail by student_name or ID. 
                            Let's map link to StudentDetail by student email or student ID if available. 
                            Since doc has user_id, let's link to details page.
                        */}
                        <Link
                          to={`/teacher/student/${sub.student_email || "unknown"}`}
                          className="font-bold text-indigo-400 hover:text-indigo-300 hover:underline"
                        >
                          {sub.student_name}
                        </Link>
                      </td>
                      <td className="py-4 px-2 font-semibold text-slate-200 truncate max-w-xs">{sub.file_name}</td>
                      <td className="py-4 px-2">{formatDate(sub.created_at)}</td>
                      <td className="py-4 px-2">
                        <Badge variant={badgeVariant}>
                          {isHigh ? "High Risk" : isMed ? "Medium Risk" : "Low Risk"}
                        </Badge>
                      </td>
                      <td className="py-4 px-2 font-mono font-bold text-slate-200">
                        {sub.ai_probability.toFixed(1)}%
                      </td>
                      <td className="py-4 px-2 text-right">
                        <Link to={`/teacher/result/${sub.id}`}>
                          <Button variant="outline" size="sm">
                            Audit
                          </Button>
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

    </div>
  );
}
export { TeacherDashboard };
