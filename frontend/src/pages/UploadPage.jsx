import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useUpload } from "../hooks/useUpload";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { DropZone } from "../components/upload/DropZone";
import { ProgressStepper } from "../components/upload/ProgressStepper";
import { Play, ArrowLeft } from "lucide-react";

export default function UploadPage() {
  const [file, setFile] = useState(null);
  const { uploadFile, isUploading, progress, error, setError } = useUpload();
  const navigate = useNavigate();

  const handleStartAnalysis = async () => {
    if (!file) return;
    setError(null);
    try {
      const data = await uploadFile(file);
      const documentId = data?.document?.document_id;
      if (documentId) {
        navigate(`/dashboard/result/${documentId}`, { state: data });
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleClear = () => {
    setFile(null);
    setError(null);
  };

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      <div className="flex items-center gap-3">
        <Link to="/dashboard">
          <button className="p-2 rounded-xl text-slate-500 hover:bg-slate-100 hover:text-slate-700 transition-colors cursor-pointer">
            <ArrowLeft size={18} />
          </button>
        </Link>
        <div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Analyze a document</h2>
          <p className="text-sm text-slate-500 mt-0.5">
            Upload a file to get a calibrated AI-writing report.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-sm flex justify-between items-center">
          <span>{error}</span>
          <button onClick={handleClear} className="font-semibold hover:underline cursor-pointer">Dismiss</button>
        </div>
      )}

      {isUploading ? (
        <Card title="Analysis in progress" subtitle="Please keep this tab open while the model runs.">
          <div className="py-8 space-y-9">
            <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden max-w-md mx-auto">
              <div className="bg-indigo-600 h-2 rounded-full transition-all duration-300 ease-out" style={{ width: `${progress}%` }} />
            </div>
            <ProgressStepper progress={progress} />
          </div>
        </Card>
      ) : (
        <Card title="Upload" subtitle="PDF, DOCX, TXT, PNG, JPG · up to 10 MB">
          <div className="space-y-6">
            <DropZone selectedFile={file} onFileSelect={setFile} />
            {file && (
              <div className="flex gap-3 justify-end">
                <Button variant="secondary" onClick={handleClear}>Clear</Button>
                <Button onClick={handleStartAnalysis} className="flex items-center gap-2">
                  <Play size={15} />
                  <span>Analyze</span>
                </Button>
              </div>
            )}
          </div>
        </Card>
      )}
    </div>
  );
}
export { UploadPage };
