import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axiosInstance from "../api/axios";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import Badge from "../components/common/Badge";
import { DownloadButton } from "../components/reports/DownloadButton";
import { Search, FileText, ArrowUpDown } from "lucide-react";
import { formatDate } from "../utils/formatters";

export default function HistoryPage() {
  const [submissions, setSubmissions] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    fetchHistory();
  }, []);

  const fetchHistory = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await axiosInstance.get("/api/uploads/my");
      setSubmissions(response.data);
    } catch (err) {
      console.error(err);
      setError("Failed to retrieve scanning history. Please check your credentials.");
    } finally {
      setIsLoading(false);
    }
  };

  const filteredSubmissions = submissions.filter((sub) =>
    sub.file_name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (isLoading) {
    return (
      <div className="h-[80vh] flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      
      {/* Title */}
      <div>
        <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
          Analysis Records
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Review, inspect, or download results of all historically executed scans.
        </p>
      </div>

      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs">
          {error}
        </div>
      )}

      {/* Filter and Content Card */}
      <Card
        title="Linguistic Audit History"
        subtitle="Manage and export scanning histories"
        headerAction={
          <div className="relative w-48 sm:w-64">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
              <Search size={14} />
            </div>
            <input
              type="text"
              placeholder="Search file name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="block w-full pl-9 pr-4 py-1.5 bg-slate-950 border border-slate-800 rounded-xl text-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-indigo-600 focus:border-transparent placeholder-slate-700"
            />
          </div>
        }
      >
        {filteredSubmissions.length === 0 ? (
          <div className="text-center py-12 text-slate-500">
            <p className="text-sm">No analysis history matched your query.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs md:text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                  <th className="py-4 px-2">Document Name</th>
                  <th className="py-4 px-2">Scan Timestamp</th>
                  <th className="py-4 px-2">Confidence Level</th>
                  <th className="py-4 px-2">AI Score</th>
                  <th className="py-4 px-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-850 text-slate-350">
                {filteredSubmissions.map((sub) => {
                  const isHigh = sub.ai_probability >= 70;
                  const isMed = sub.ai_probability >= 40 && sub.ai_probability < 70;
                  const badgeVariant = isHigh ? "danger" : isMed ? "warning" : "success";

                  return (
                    <tr key={sub.id} className="hover:bg-slate-900/35 transition-colors">
                      <td className="py-4 px-2 font-semibold text-slate-200 truncate max-w-xs">
                        {sub.file_name}
                      </td>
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
                        <div className="flex gap-2 justify-end">
                          <Link to={`/dashboard/result/${sub.id}`}>
                            <Button variant="outline" size="sm">
                              Inspect
                            </Button>
                          </Link>
                          <DownloadButton submissionId={sub.id} type="pdf" className="hidden sm:flex max-w-[120px]" />
                        </div>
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
export { HistoryPage };
