import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FileCheck, Type, Gauge, Plus } from "lucide-react";
import axiosInstance from "../api/axios";
import StatCard from "../components/StatCard";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { formatDate } from "../utils/formatters";

export default function StudentDashboard() {
  const [documents, setDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    (async () => {
      setIsLoading(true);
      setError(null);
      try {
        const response = await axiosInstance.get("/api/v2/documents");
        setDocuments(response.data);
      } catch (err) {
        console.error(err);
        setError("Failed to retrieve your documents. Please check your connection.");
      } finally {
        setIsLoading(false);
      }
    })();
  }, []);

  const total = documents.length;
  const totalWords = documents.reduce((a, d) => a + (d.word_count || 0), 0);
  const avgWords = total ? Math.round(totalWords / total) : 0;

  if (isLoading) {
    return <div className="h-[70vh] flex items-center justify-center"><Spinner size="lg" /></div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Dashboard</h1>
          <p className="text-sm text-slate-500 mt-1">
            Upload a document for a calibrated AI-writing report. Results are an estimate, not proof.
          </p>
        </div>
        <Link to="/dashboard/upload">
          <Button className="flex items-center gap-2"><Plus size={16} /><span>Analyze a document</span></Button>
        </Link>
      </div>

      {error && <div className="p-4 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-sm">{error}</div>}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        <StatCard title="Documents" value={total} icon={<FileCheck size={20} />} color="bg-indigo-600" />
        <StatCard title="Total words" value={totalWords.toLocaleString()} subtitle="Across all uploads" icon={<Type size={20} />} color="bg-violet-600" />
        <StatCard title="Avg words / doc" value={avgWords.toLocaleString()} subtitle="Document length" icon={<Gauge size={20} />} color="bg-sky-600" />
      </div>

      <Card title="Recent documents" subtitle="Open one to see its calibrated report">
        {documents.length === 0 ? (
          <div className="text-center py-14 text-slate-400">
            <p className="text-sm">No documents yet. Upload a file to get started.</p>
          </div>
        ) : (
          <div className="overflow-x-auto -mx-6 px-6">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-slate-400 text-xs uppercase tracking-wide border-b border-slate-100">
                  <th className="py-3 pr-2 font-medium">Document</th>
                  <th className="py-3 px-2 font-medium">Uploaded</th>
                  <th className="py-3 px-2 font-medium">Words</th>
                  <th className="py-3 px-2 font-medium">Type</th>
                  <th className="py-3 pl-2 font-medium text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {documents.slice(0, 6).map((d) => (
                  <tr key={d.document_id} className="hover:bg-slate-50 transition-colors">
                    <td className="py-3 pr-2 font-medium text-slate-900 truncate max-w-xs">{d.filename}</td>
                    <td className="py-3 px-2 text-slate-500">{formatDate(d.created_at)}</td>
                    <td className="py-3 px-2 font-mono text-slate-600 tabular-nums">{d.word_count ?? "—"}</td>
                    <td className="py-3 px-2 uppercase text-slate-400 text-xs">{d.file_type}</td>
                    <td className="py-3 pl-2 text-right">
                      <Link to={`/dashboard/result/${d.document_id}`}>
                        <Button variant="outline" size="sm">Open</Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
export { StudentDashboard };
