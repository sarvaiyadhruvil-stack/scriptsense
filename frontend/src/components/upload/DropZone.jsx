import React, { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { UploadCloud, FileText } from "lucide-react";
import { formatFileSize } from "../../utils/formatters";

export const DropZone = ({ onFileSelect, selectedFile, maxMb = 10 }) => {
  const onDrop = useCallback(
    (acceptedFiles) => {
      if (acceptedFiles && acceptedFiles.length > 0) onFileSelect(acceptedFiles[0]);
    },
    [onFileSelect]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "text/plain": [".txt"],
      "image/png": [".png"],
      "image/jpeg": [".jpg", ".jpeg"],
    },
    multiple: false,
    maxSize: maxMb * 1024 * 1024,
  });

  return (
    <div
      {...getRootProps()}
      className={`border-2 border-dashed rounded-2xl p-10 flex flex-col items-center justify-center cursor-pointer transition-colors duration-200 ${
        isDragActive
          ? "border-indigo-400 bg-indigo-50"
          : selectedFile
          ? "border-emerald-400 bg-emerald-50"
          : "border-slate-300 bg-slate-50 hover:border-indigo-300 hover:bg-indigo-50/40"
      }`}
    >
      <input {...getInputProps()} />

      {selectedFile ? (
        <div className="flex flex-col items-center text-center">
          <div className="p-3.5 bg-emerald-100 text-emerald-600 rounded-full mb-4">
            <FileText size={32} />
          </div>
          <h4 className="text-slate-900 font-semibold mb-1 text-sm break-all max-w-md">
            {selectedFile.name}
          </h4>
          <p className="text-slate-500 text-xs">{formatFileSize(selectedFile.size)} · ready to analyse</p>
          <p className="text-indigo-600 text-xs font-medium mt-4">Click or drag to replace</p>
        </div>
      ) : (
        <div className="flex flex-col items-center text-center">
          <div className="p-3.5 bg-indigo-100 text-indigo-600 rounded-full mb-4">
            <UploadCloud size={32} />
          </div>
          <h4 className="text-slate-900 font-semibold mb-1.5 text-sm">Drag and drop a document</h4>
          <p className="text-slate-500 text-xs mb-1">PDF, DOCX, TXT, PNG, JPG · up to {maxMb} MB</p>
          <p className="text-slate-400 text-[11px]">For a confident result, use at least ~150 words of text.</p>
        </div>
      )}
    </div>
  );
};

export default DropZone;
