import React, { useEffect, useState } from "react";
import axiosInstance from "../api/axios";
import { Card } from "../components/common/Card";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { Fingerprint, Upload, AlertCircle, FileText, CheckCircle, RefreshCw } from "lucide-react";

export default function WritingProfile() {
  const [profile, setProfile] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sampleText, setSampleText] = useState("");
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    fetchProfile();
  }, []);

  const fetchProfile = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await axiosInstance.get("/api/profile");
      setProfile(response.data);
    } catch (err) {
      // 404 is normal if profile is not trained yet
      if (err.response?.status === 404) {
        setProfile(null);
      } else {
        setError("Failed to fetch writing style profile.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleUploadSample = async (e) => {
    e.preventDefault();
    if (sampleText.split(/\s+/).filter(Boolean).length < 100) {
      setError("Please input a sample text of at least 100 words.");
      return;
    }
    
    setIsSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    
    try {
      const response = await axiosInstance.post("/api/profile/upload", {
        sample_text: sampleText
      });
      setProfile(response.data);
      setSampleText("");
      setSuccessMsg("Writing sample successfully processed. Style fingerprint updated!");
      setTimeout(() => setSuccessMsg(null), 5000);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to process writing sample.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleResetProfile = async () => {
    if (!window.confirm("Are you sure you want to clear your style fingerprint? You will need to upload new samples to compare style deviation.")) {
      return;
    }
    
    setIsLoading(true);
    setError(null);
    try {
      await axiosInstance.post("/api/profile/reset");
      setProfile(null);
      setSuccessMsg("Writing style profile successfully reset.");
      setTimeout(() => setSuccessMsg(null), 5000);
    } catch (err) {
      setError("Failed to reset writing profile.");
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

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      
      {/* Title */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-gradient-to-tr from-indigo-600 to-cyan-500 rounded-xl text-white shadow-lg">
          <Fingerprint size={24} />
        </div>
        <div>
          <h2 className="text-xl md:text-2xl font-black text-slate-100 tracking-tight">
            Style Signature Fingerprint
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Train the platforms' comparator by uploading historical homework/essays you wrote yourself.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs flex gap-2 items-center">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {successMsg && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 rounded-xl text-xs flex gap-2 items-center">
          <CheckCircle size={16} />
          <span>{successMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        
        {/* Style Metrics Breakdown */}
        <Card title="Fingerprint Metrics" subtitle="Linguistic centroid metrics" className="md:col-span-1">
          {!profile ? (
            <div className="text-center py-8 text-slate-500 space-y-4">
              <p className="text-xs">
                Fingerprint signature not initialized. Upload at least one sample to calibrate style benchmarks.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Metrics */}
              <div className="p-4 bg-slate-950/20 border border-slate-850 rounded-xl text-center">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block mb-1">
                  Samples Uploaded
                </span>
                <span className="text-2xl font-black text-slate-200">{profile.sample_count}</span>
              </div>

              <div className="p-4 bg-slate-950/20 border border-slate-850 rounded-xl text-center">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block mb-1">
                  Avg Sentence Length
                </span>
                <span className="text-xl font-black text-slate-200">
                  {profile.avg_sentence_length.toFixed(1)} words
                </span>
              </div>

              <div className="p-4 bg-slate-950/20 border border-slate-850 rounded-xl text-center">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block mb-1">
                  Vocabulary Diversity
                </span>
                <span className="text-xl font-black text-slate-200">
                  {(profile.vocabulary_richness * 100).toFixed(1)}%
                </span>
              </div>

              <div className="pt-4 border-t border-slate-800">
                <Button variant="danger" size="sm" onClick={handleResetProfile} className="w-full">
                  Clear Signature Profile
                </Button>
              </div>
            </div>
          )}
        </Card>

        {/* Input Form */}
        <Card title="Add Writing Sample" subtitle="Submit your own writing (at least 100 words). Copy-paste past school essays, reports, or research summaries to build an authentic footprint." className="md:col-span-2">
          <form onSubmit={handleUploadSample} className="space-y-4">
            <div>
              <textarea
                required
                value={sampleText}
                onChange={(e) => setSampleText(e.target.value)}
                rows={8}
                className="block w-full p-4 bg-slate-950 border border-slate-800 rounded-xl text-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-600 focus:border-transparent placeholder-slate-700 leading-relaxed"
                placeholder="Once upon a time... (or paste your academic essays here to calibrate style thresholds)"
              />
              <div className="flex justify-between items-center mt-2 text-[10px] text-slate-500">
                <span>Min: 100 words</span>
                <span>Word count: {sampleText.split(/\s+/).filter(Boolean).length}</span>
              </div>
            </div>

            <div className="flex justify-end">
              <Button type="submit" disabled={isSubmitting} className="flex items-center gap-2">
                {isSubmitting ? (
                  <>
                    <RefreshCw className="animate-spin" size={14} />
                    <span>Analyzing Style...</span>
                  </>
                ) : (
                  <>
                    <Upload size={14} />
                    <span>Train Fingerprint</span>
                  </>
                )}
              </Button>
            </div>
          </form>
        </Card>

      </div>

    </div>
  );
}
export { WritingProfile };
