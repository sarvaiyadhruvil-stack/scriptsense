import React, { useState } from "react";
import { Download, FileDown, Loader2 } from "lucide-react";
import axiosInstance from "../../api/axios";
import { Button } from "../common/Button";

export const DownloadButton = ({ submissionId, type = "pdf", className = "" }) => {
  const [isDownloading, setIsDownloading] = useState(false);

  const handleDownload = async (e) => {
    e.stopPropagation();
    setIsDownloading(true);
    try {
      const response = await axiosInstance.get(`/api/reports/${submissionId}/${type}`, {
        responseType: "blob",
      });
      
      const blob = new Blob([response.data], {
        type: type === "pdf" ? "application/pdf" : "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
      });
      
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `ScriptSense_Report_${submissionId}.${type}`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error(`Download failed: ${error}`);
      alert("Failed to retrieve the report. Please try again.");
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <Button
      variant="outline"
      size="sm"
      onClick={handleDownload}
      disabled={isDownloading}
      className={`w-full flex items-center justify-center gap-2 ${className}`}
    >
      {isDownloading ? (
        <Loader2 className="animate-spin" size={14} />
      ) : type === "pdf" ? (
        <FileDown size={14} />
      ) : (
        <Download size={14} />
      )}
      <span>{type.toUpperCase()} Report</span>
    </Button>
  );
};
export default DownloadButton;
