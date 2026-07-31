import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileCheck, Sparkles, AlertTriangle, PlayCircle } from "lucide-react";
import axiosInstance from "../api/axios";
import StatCard from "../components/StatCard";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { TrendChart } from "../components/dashboard/TrendChart";
import { AlertList } from "../components/dashboard/AlertList";
import { formatDate } from "../utils/formatters";
import Badge from "../components/common/Badge";

export default function StudentDashboard() {
  const [submissions, setSubmissions] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await axiosInstance.get("/api/uploads/my");
      setSubmissions(response.data);
    } catch (err) {
      console.error(err);
      setError("Failed to retrieve scans. Please verify your connection.");
    } finally {
      setIsLoading(false);
    }
  };

  const getStats = () => {
    const total = submissions.length;
    if (total === 0) {
      return { total: 0, avgScore: 0, highRisk: 0 };
    }
    const sum = submissions.reduce((acc, curr) => acc + curr.ai_probability, 0);
    const avgScore = sum / total;
    const highRisk = submissions.filter((s) => s.ai_probability >= 70.0).length;
    
    return { total, avgScore: roundScore(avgScore), highRisk };
  };

  const roundScore = (score) => {
    return Math.round(score * 10) / 10;
  };

  const { total, avgScore, highRisk } = getStats();
  const highRiskAlerts = submissions.filter((s) => s.ai_probability >= 70.0).slice(0, 3);

  if (isLoading) {
    return (
      <div className="h-[80vh] flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      
      {/* Welcome header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
            Student Analytics Hub
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Review scan history, evaluate writing deviation risks, and execute document analyses.
          </p>
        </div>
        <Link to="/dashboard/upload">
          <Button className="flex items-center gap-2">
            <PlayCircle size={16} />
            <span>Analyze Document</span>
          </Button>
        </Link>
      </div>

      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs">
          {error}
        </div>
      )}

      {/* Stats row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <StatCard
          title="Total Scanned Files"
          value={total}
          icon={<FileCheck size={20} />}
          color="bg-indigo-600 shadow-indigo-600/20 shadow-md"
        />
        <StatCard
          title="Avg AI Probability"
          value={`${avgScore}%`}
          subtitle="Probability based score average"
          icon={<Sparkles size={20} />}
          color="bg-purple-600 shadow-purple-600/20 shadow-md"
        />
        <StatCard
          title="High Risk Anomalies"
          value={highRisk}
          subtitle="Score above 70% probability"
          icon={<AlertTriangle size={20} />}
          color="bg-red-600 shadow-red-600/20 shadow-md"
        />
      </div>

      {/* Visual Charts section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Trend Area Chart */}
        <div className="lg:col-span-2">
          <Card title="AI Probability Score Trends" subtitle="Overview of scans chronological progressions">
            <TrendChart data={submissions} />
          </Card>
        </div>
        
        {/* High Risk Alerts */}
        <div>
          <Card title="High Risk Anomalies" subtitle="Scans exceeding 70% AI probability">
            <AlertList alerts={highRiskAlerts} />
          </Card>
        </div>
        
      </div>

      {/* Scan History Table */}
      <Card title="Recent Scanning History" subtitle="List of latest files analyzed">
        {submissions.length === 0 ? (
          <div className="text-center py-12 text-slate-500">
            <p className="text-sm">No scans found. Upload a file to get started.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs md:text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                  <th className="py-4 px-2">Document</th>
                  <th className="py-4 px-2">Analysis Date</th>
                  <th className="py-4 px-2">Risk Rating</th>
                  <th className="py-4 px-2">AI Score</th>
                  <th className="py-4 px-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-850 text-slate-350">
                {submissions.slice(0, 5).map((sub) => {
                  const isHigh = sub.ai_probability >= 70;
                  const isMed = sub.ai_probability >= 40 && sub.ai_probability < 70;
                  const badgeVariant = isHigh ? "danger" : isMed ? "warning" : "success";
                  
                  return (
                    <tr key={sub.id} className="hover:bg-slate-900/35 transition-colors">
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
                        <Link to={`/dashboard/result/${sub.id}`}>
                          <Button variant="outline" size="sm">
                            Inspect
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
export { StudentDashboard };
