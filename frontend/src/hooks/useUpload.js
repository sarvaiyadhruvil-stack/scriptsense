import { useState } from "react";
import axiosInstance from "../api/axios";

export const useUpload = () => {
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const uploadFile = async (file) => {
    setIsUploading(true);
    setProgress(0);
    setError(null);
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await axiosInstance.post("/api/uploads/analyze", formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
        onUploadProgress: (progressEvent) => {
          const percentCompleted = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          setProgress(Math.min(percentCompleted, 95));
        },
      });
      setProgress(100);
      setResult(response.data);
      return response.data;
    } catch (err) {
      const errMsg = err.response?.data?.detail || "Upload and analysis failed. Please verify the document format.";
      setError(errMsg);
      throw new Error(errMsg);
    } finally {
      setIsUploading(false);
    }
  };

  return {
    uploadFile,
    isUploading,
    progress,
    error,
    result,
    setError
  };
};
