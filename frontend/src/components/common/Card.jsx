import React from "react";

export const Card = ({ children, className = "", title = "", subtitle = "", headerAction = null }) => {
  return (
    <div className={`bg-slate-900/60 backdrop-blur-md border border-slate-800/80 rounded-xl p-6 shadow-xl ${className}`}>
      {(title || subtitle || headerAction) && (
        <div className="flex items-center justify-between mb-6 pb-4 border-b border-slate-850">
          <div>
            {title && <h3 className="text-lg font-bold text-slate-100">{title}</h3>}
            {subtitle && <p className="text-xs text-slate-400 mt-1">{subtitle}</p>}
          </div>
          {headerAction && <div>{headerAction}</div>}
        </div>
      )}
      {children}
    </div>
  );
};
