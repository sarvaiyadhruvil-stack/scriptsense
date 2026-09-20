import React from "react";
import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import {
  LayoutDashboard,
  Upload,
  History,
  Fingerprint,
  Users,
  Settings,
  BrainCircuit
} from "lucide-react";

export default function Sidebar() {
  const { user } = useAuth();
  const location = useLocation();

  const getLinks = () => {
    switch (user?.role) {
      case "admin":
        return [
          { path: "/admin", label: "Admin Console", icon: <LayoutDashboard size={18} /> },
          { path: "/admin/users", label: "User Control", icon: <Users size={18} /> },
        ];
      case "teacher":
        return [
          { path: "/teacher", label: "Classroom Stats", icon: <LayoutDashboard size={18} /> },
        ];
      default: // student
        return [
          { path: "/dashboard", label: "My Hub", icon: <LayoutDashboard size={18} /> },
          { path: "/dashboard/upload", label: "Scan Document", icon: <Upload size={18} /> },
          { path: "/dashboard/history", label: "Scan History", icon: <History size={18} /> },
          { path: "/dashboard/profile", label: "Style Signature", icon: <Fingerprint size={18} /> },
        ];
    }
  };

  const links = getLinks();

  const isActive = (path) => {
    if (path === "/dashboard" || path === "/teacher" || path === "/admin") {
      return location.pathname === path;
    }
    return location.pathname.startsWith(path);
  };

  return (
    <aside className="w-64 bg-slate-950 border-r border-slate-800 text-slate-100 flex flex-col flex-shrink-0 h-screen">
      {/* Brand Logo */}
      <div className="p-6 border-b border-slate-850 flex items-center gap-3">
        <div className="p-2 bg-gradient-to-tr from-indigo-600 to-cyan-500 rounded-xl text-white shadow-lg shadow-indigo-500/20">
          <BrainCircuit size={20} />
        </div>
        <div>
          <span className="font-extrabold text-base tracking-tight text-slate-100">
            ScriptSense
          </span>
          <p className="text-[9px] text-slate-500 font-bold uppercase tracking-wider">
            Writing Intelligence
          </p>
        </div>
      </div>
      
      {/* Navigation */}
      <nav className="flex-grow p-4 space-y-1.5 overflow-y-auto">
        {links.map((link) => {
          const active = isActive(link.path);
          return (
            <Link
              key={link.path}
              to={link.path}
              className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200 text-sm font-semibold border ${
                active
                  ? "bg-slate-900 border-slate-800 text-slate-150 shadow-inner"
                  : "bg-transparent border-transparent text-slate-400 hover:bg-slate-900/40 hover:text-slate-200"
              }`}
            >
              <span className={active ? "text-indigo-400" : ""}>{link.icon}</span>
              <span>{link.label}</span>
            </Link>
          );
        })}
      </nav>
      
      {/* Footer Info */}
      <div className="p-4 border-t border-slate-850 bg-slate-900/20 text-center">
        <p className="text-[10px] text-slate-500 font-medium">
          ScriptSense Intelligence Engine
        </p>
        <span className="text-[9px] text-slate-600 font-mono mt-1 block">
          Running Production v1.0
        </span>
      </div>
    </aside>
  );
}
export { Sidebar };
