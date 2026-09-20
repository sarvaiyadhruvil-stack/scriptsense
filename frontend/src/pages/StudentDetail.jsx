import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import axiosInstance from "../api/axios";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import Badge from "../components/common/Badge";
import StatCard from "../components/StatCard";
import { WritingEvolutionChart } from "../components/charts/WritingEvolutionChart";
import { RiskPieChart } from "../components/charts/RiskPieChart";
import { formatDate } from "../utils/formatters";
import { ArrowLeft, User, FileText, Sparkles, Fingerprint } from "lucide-react";

export default function StudentDetail() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchStudentDetail();
  }, [id]);

  const fetchStudentDetail = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await axiosInstance.get(`/api/teacher/students/${id}`);
      setData(response.data);
    } catch (err) {
      console.error(err);
      setError("Failed to fetch student analysis logs.");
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

  if (error || !data) {
    return (
      <div className="space-y-6 max-w-2xl mx-auto py-10">
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs text-center">
          {error || "An unexpected error occurred."}
        </div>
        <div className="text-center">
          <Link to="/teacher">
            <Button>Back to Classroom</Button>
          </Link>
        </div>
      </div>
    );
  }

  const { name, email, total_submissions, average_ai_probability, submissions, writing_profile } = data;

  return (
    <div className="space-y-6">
      
      {/* Header */}
      <div className="flex items-center gap-3">
        <Link to="/teacher">
          <button className="p-2 bg-slate-900 border border-slate-805 hover:bg-slate-800 rounded-xl text-slate-400 hover:text-slate-200 cursor-pointer">
            <ArrowLeft size={16} />
          </button>
        </Link>
        <div>
          <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
            Student Audit Log
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Student: {name} ({email})
          </p>
        </div>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <StatCard
          title="Student Name"
          value={name}
          subtitle={email}
          icon={<User size={20} />}
          color="bg-indigo-600/20 text-indigo-400 border border-indigo-500/20"
        />
        <StatCard
          title="Total Scans Audited"
          value={total_submissions}
          icon={<FileText size={20} />}
          color="bg-purple-600 shadow-purple-600/20 shadow-md"
        />
        <StatCard
          title="Avg AI Probability"
          value={`${average_ai_probability.toFixed(1)}%`}
          icon={<Sparkles size={20} />}
          color="bg-red-650 shadow-red-600/20 shadow-md"
        />
      </div>

      {/* Visual Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Evolution curve */}
        <div className="lg:col-span-2">
          <Card title="Linguistic Style Evolution" subtitle="Sequential progression of AI probability scores">
            <WritingEvolutionChart submissions={submissions} />
          </Card>
        </div>

        {/* Risk profile segments */}
        <div>
          <Card title="Student Risk Segmentations" subtitle="Low vs Med vs High risk submissions">
            <RiskPieChart submissions={submissions} />
          </Card>
        </div>

      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Submissions list */}
        <div className="lg:col-span-2">
          <Card title="Submission Scans" subtitle="Historical records of student files scanned">
            {submissions.length === 0 ? (
              <p className="text-slate-500 text-xs text-center py-6">No historical records available.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs md:text-sm">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                      <th className="py-4 px-2">File</th>
                      <th className="py-4 px-2">Analyzed On</th>
                      <th className="py-4 px-2">Risk</th>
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

        {/* Writing Profile Comparison Details */}
        <div>
          <Card title="Linguistic Fingerprint" subtitle="Established writing style benchmark metrics">
            {!writing_profile ? (
              <div className="text-center py-8 text-slate-500 text-xs">
                Student has not calibrated their style signature profile.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="p-3 bg-indigo-600/10 border border-indigo-500/20 text-indigo-400 rounded-xl flex gap-3 items-center">
                  <Fingerprint size={20} />
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-500 block leading-tight">
                      Signature Status
                    </span>
                    <span className="text-xs font-bold text-slate-200">Calibrated & Active</span>
                  </div>
                </div>

                <div className="p-4 bg-slate-950/20 border border-slate-850 rounded-xl">
                  <div className="flex justify-between items-center text-xs">
                    <span className="text-slate-500">Style Samples</span>
                    <span className="font-bold text-slate-200">{writing_profile.sample_count} samples</span>
                  </div>
                </div>

                <div className="p-4 bg-slate-950/20 border border-slate-850 rounded-xl">
                  <div className="flex justify-between items-center text-xs">
                    <span className="text-slate-500">Sentence Length</span>
                    <span className="font-bold text-slate-200">
                      {writing_profile.avg_sentence_length.toFixed(1)} words
                    </span>
                  </div>
                </div>

                <div className="p-4 bg-slate-950/20 border border-slate-850 rounded-xl">
                  <div className="flex justify-between items-center text-xs">
                    <span className="text-slate-500">Vocab Diversity</span>
                    <span className="font-bold text-slate-200">
                      {(writing_profile.vocabulary_richness * 100).toFixed(1)}%
                    </span>
                  </div>
                </div>

                <p className="text-[10px] text-slate-500 text-center leading-relaxed italic pt-2">
                  System calculates style deviation for new uploads using these benchmarks.
                </p>
              </div>
            )}
          </Card>
        </div>

      </div>

    </div>
  );
}
export { StudentDetail };
