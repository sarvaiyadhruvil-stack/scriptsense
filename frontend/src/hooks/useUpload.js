import { useState } from "react";
import axiosInstance from "../api/axios";

/**
 * Two-step ScriptSense v2 flow:
 *   1) POST /api/v2/documents                      -> upload + parse, returns document_id
 *   2) POST /api/v2/documents/{id}/ai-analysis     -> run the trained model, returns the report
 * Returns { document, report }. No score is produced client-side; everything comes from the API.
 */
export const useUpload = () => {
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const apiError = (err, fallback) =>
    err.response?.data?.detail?.message ||
    err.response?.data?.detail ||
    fallback;

  const uploadFile = async (file) => {
    setIsUploading(true);
    setProgress(0);
    setError(null);
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      // Step 1: upload + parse
      const docRes = await axiosInstance.post("/api/v2/documents", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (e) => {
          if (!e.total) return;
          // Upload is the first half of the bar; analysis is the second half.
          setProgress(Math.min(Math.round((e.loaded * 50) / e.total), 50));
        },
      });
      const document = docRes.data;
      const documentId = document.document_id;
      if (!documentId) throw new Error("Upload did not return a document id.");

      // Step 2: run the trained model
      setProgress(65);
      const reportRes = await axiosInstance.post(
        `/api/v2/documents/${documentId}/ai-analysis`
      );
      setProgress(100);

      const out = { document, report: reportRes.data };
      setResult(out);
      return out;
    } catch (err) {
      const msg =
        err.response?.status === 503
          ? "The AI-writing model is not available on the server right now (no trained model configured)."
          : apiError(err, "Upload and analysis failed. Please verify the document format.");
      setError(msg);
      throw new Error(msg);
    } finally {
      setIsUploading(false);
    }
  };

  return { uploadFile, isUploading, progress, error, result, setError };
};
