import React from "react";

export const Spinner = ({ size = "md", className = "" }) => {
  const sizes = {
    sm: "w-4 h-4 border-2",
    md: "w-8 h-8 border-[3px]",
    lg: "w-11 h-11 border-4",
  };

  return (
    <div className={`flex items-center justify-center ${className}`}>
      <div
        className={`${sizes[size]} border-slate-200 border-t-indigo-600 rounded-full animate-spin`}
      />
    </div>
  );
};

export default Spinner;
