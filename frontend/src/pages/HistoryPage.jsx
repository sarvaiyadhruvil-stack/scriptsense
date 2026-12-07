import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axiosInstance from "../api/axios";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { Search } from "lucide-react";
import { formatDate } from "../utils/formatters";

export default function HistoryPage() {
  const [documents, setDocuments] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    (async () => {
      setIsLoading(true);
      setError(null);
      try {
        const response = await axiosInstance.get("/api/v2/documents");
        setDocuments(response.data);
      } catch (err) {
        console.error(err);
        setError("Failed to retrieve document history.");
      } finally {
        setIsLoading(false);
      }
    })();
  }, []);

  const filtered = documents.filter((d) =>
    (d.filename || "").toLowerCase().includes(searchQuery.toLowerCase())
  );

  if (isLoading) {
    return <div className="h-[70vh] flex items-center justify-center"><Spinner size="lg" /></div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Documents</h1>
        <p className="text-sm text-slate-500 mt-1">Your uploaded documents. Open one to see its report.</p>
      </div>

      {error && <div className="p-4 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-sm">{error}</div>}

      <Card
        title="All documents"
        headerAction={
          <div className="relative w-48 sm:w-64">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-400 pointer-events-none">
              <Search size={14} />
            </div>
            <input type="text" placeholder="Search by name…" value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="block w-full pl-9 pr-3 py-2 bg-white border border-slate-300 rounded-xl text-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-500 placeholder-slate-400" />
          </div>
        }
      >
        {filtered.length === 0 ? (
          <div className="text-center py-14 text-slate-400"><p className="text-sm">No documents matched your search.</p></div>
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
                {filtered.map((d) => (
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
export { HistoryPage };
