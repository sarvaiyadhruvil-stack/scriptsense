import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useUpload } from "../hooks/useUpload";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { DropZone } from "../components/upload/DropZone";
import { ProgressStepper } from "../components/upload/ProgressStepper";
import { Play, ArrowLeft, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";

export default function UploadPage() {
  const [file, setFile] = useState(null);
  const { uploadFile, isUploading, progress, error, setError } = useUpload();
  const navigate = useNavigate();

  const handleStartAnalysis = async () => {
    if (!file) return;
    setError(null);
    try {
      const data = await uploadFile(file);
      if (data && data.submission_id) {
        navigate(`/dashboard/result/${data.submission_id}`, { state: data });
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
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Title */}
      <div className="flex items-center gap-3">
        <Link to="/dashboard">
          <button className="p-2 bg-slate-900 border border-slate-805 hover:bg-slate-800 rounded-xl text-slate-400 hover:text-slate-200 cursor-pointer">
            <ArrowLeft size={16} />
          </button>
        </Link>
        <div>
          <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
            Analyze Document
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Submit files to execute full multi-tier writing style analyses.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs flex justify-between items-center">
          <span>{error}</span>
          <button onClick={handleClear} className="text-red-400 font-bold hover:underline cursor-pointer">
            Dismiss
          </button>
        </div>
      )}

      {isUploading ? (
        <Card title="AI Analysis In Progress..." subtitle="Linguistic classifiers are analyzing word structures and styles. Please keep this browser window open.">
          <div className="py-10 space-y-10">
            {/* Animated bar progress */}
            <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden max-w-md mx-auto">
              <div
                className="bg-indigo-600 h-2 rounded-full transition-all duration-300 ease-out"
                style={{ width: `${progress}%` }}
              />
            </div>
            {/* Step messages */}
            <ProgressStepper progress={progress} />
          </div>
        </Card>
      ) : (
        <Card title="Upload Submissions" subtitle="PDF, PNG, JPG, and JPEG file types are supported. Maximum file size allowed is 10MB.">
          <div className="space-y-6">
            <DropZone selectedFile={file} onFileSelect={setFile} />

            {file && (
              <div className="flex gap-4 justify-end">
                <Button variant="secondary" onClick={handleClear}>
                  Clear File
                </Button>
                <Button
                  onClick={handleStartAnalysis}
                  className="flex items-center gap-2"
                >
                  <Play size={14} />
                  <span>Execute Analysis</span>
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
