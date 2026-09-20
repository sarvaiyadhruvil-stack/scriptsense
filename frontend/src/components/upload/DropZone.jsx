import React, { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { UploadCloud, FileText, Image as ImageIcon } from "lucide-react";
import { formatFileSize } from "../../utils/formatters";

export const DropZone = ({ onFileSelect, selectedFile, maxMb = 10 }) => {
  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles && acceptedFiles.length > 0) {
      onFileSelect(acceptedFiles[0]);
    }
  }, [onFileSelect]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "image/png": [".png"],
      "image/jpeg": [".jpg", ".jpeg"],
    },
    multiple: false,
    maxSize: maxMb * 1024 * 1024,
  });

  return (
    <div
      {...getRootProps()}
      className={`border-2 border-dashed rounded-2xl p-10 flex flex-col items-center justify-center cursor-pointer transition-all duration-300 ${
        isDragActive
          ? "border-indigo-500 bg-indigo-500/5 shadow-inner scale-[0.99]"
          : selectedFile
          ? "border-emerald-500 bg-emerald-500/5 hover:border-emerald-400"
          : "border-slate-800 bg-slate-900/40 hover:border-indigo-500/50 hover:bg-slate-900/60"
      }`}
    >
      <input {...getInputProps()} />
      
      {selectedFile ? (
        <div className="flex flex-col items-center text-center">
          <div className="p-4 bg-emerald-500/10 text-emerald-400 rounded-full mb-4">
            {selectedFile.type.includes("pdf") ? (
              <FileText size={36} />
            ) : (
              <ImageIcon size={36} />
            )}
          </div>
          <h4 className="text-slate-200 font-semibold mb-1 text-sm md:text-base break-all max-w-xs md:max-w-md">
            {selectedFile.name}
          </h4>
          <p className="text-slate-400 text-xs">
            {formatFileSize(selectedFile.size)} • Ready for analysis
          </p>
          <p className="text-indigo-400 text-xs font-medium mt-4 hover:underline">
            Click or drag to replace
          </p>
        </div>
      ) : (
        <div className="flex flex-col items-center text-center">
          <div className="p-4 bg-indigo-600/10 text-indigo-400 rounded-full mb-4">
            <UploadCloud size={36} />
          </div>
          <h4 className="text-slate-200 font-semibold mb-2 text-sm md:text-base">
            Drag and drop your file here
          </h4>
          <p className="text-slate-400 text-xs mb-1">
            Supports PDF documents and Images (PNG, JPG, JPEG)
          </p>
          <p className="text-slate-500 text-[10px]">
            Maximum file size: {maxMb}MB
          </p>
        </div>
      )}
    </div>
  );
};
