import React from "react";
import { useAuth } from "../hooks/useAuth";
import { User, LogOut, Settings } from "lucide-react";
import { Link } from "react-router-dom";

export default function Navbar() {
  const { user, logout } = useAuth();

  return (
    <header className="bg-slate-900 border-b border-slate-800 px-6 py-4 flex items-center justify-between shadow-xl">
      <div className="flex items-center gap-3">
        <h1 className="text-lg md:text-xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 to-cyan-400">
          ScriptSense
        </h1>
        <span className="hidden md:inline px-2 py-0.5 bg-slate-800 text-[10px] text-slate-400 border border-slate-700/50 rounded-md font-mono">
          v1.0 Production
        </span>
      </div>
      
      <div className="flex items-center gap-4">
        {/* User Card */}
        <div className="flex items-center gap-3 bg-slate-950/40 border border-slate-800 px-3 py-1.5 rounded-xl">
          <div className="p-1.5 bg-slate-800 rounded-lg text-indigo-400">
            <User size={16} />
          </div>
          <div className="hidden sm:block text-left">
            <div className="text-xs font-semibold text-slate-200 leading-tight">
              {user?.name}
            </div>
            <span className="text-[9px] text-indigo-400 font-bold uppercase tracking-widest leading-none">
              {user?.role}
            </span>
          </div>
        </div>

        {/* Settings button */}
        <Link
          to="/dashboard/settings"
          className="p-2 bg-slate-950/30 hover:bg-slate-850 border border-slate-800 hover:border-slate-700/60 rounded-xl text-slate-400 hover:text-slate-200 transition-all cursor-pointer"
          title="Account Settings"
        >
          <Settings size={18} />
        </Link>
        
        {/* Logout button */}
        <button
          onClick={logout}
          className="flex items-center gap-2 bg-red-650 hover:bg-red-550 border border-red-500/20 px-3 py-2 rounded-xl text-xs font-semibold text-slate-100 transition-all cursor-pointer"
        >
          <LogOut size={14} />
          <span className="hidden sm:inline">Logout</span>
        </button>
      </div>
    </header>
  );
}
