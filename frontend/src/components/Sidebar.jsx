import React from "react";
import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import {
  LayoutDashboard,
  FileSearch,
  History,
  Fingerprint,
  Users,
  ShieldCheck,
} from "lucide-react";

export default function Sidebar() {
  const { user } = useAuth();
  const location = useLocation();

  const getLinks = () => {
    switch (user?.role) {
      case "admin":
        return [
          { path: "/admin", label: "Overview", icon: <LayoutDashboard size={18} /> },
          { path: "/admin/users", label: "Users", icon: <Users size={18} /> },
        ];
      case "teacher":
        return [
          { path: "/teacher", label: "Overview", icon: <LayoutDashboard size={18} /> },
        ];
      default:
        return [
          { path: "/dashboard", label: "Dashboard", icon: <LayoutDashboard size={18} /> },
          { path: "/dashboard/upload", label: "Analyze", icon: <FileSearch size={18} /> },
          { path: "/dashboard/history", label: "Documents", icon: <History size={18} /> },
          { path: "/dashboard/profile", label: "Writing Profile", icon: <Fingerprint size={18} /> },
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
    <aside className="w-64 bg-white border-r border-slate-200 text-slate-700 flex flex-col flex-shrink-0 h-screen">
      {/* Brand */}
      <div className="px-6 h-16 flex items-center gap-3 border-b border-slate-100">
        <div className="p-2 bg-indigo-600 rounded-xl text-white shadow-sm">
          <ShieldCheck size={18} />
        </div>
        <div className="leading-tight">
          <span className="font-bold text-[15px] tracking-tight text-slate-900">ScriptSense</span>
          <p className="text-[10px] text-slate-400 font-medium">Academic Integrity</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-grow p-3 space-y-1 overflow-y-auto">
        {links.map((link) => {
          const active = isActive(link.path);
          return (
            <Link
              key={link.path}
              to={link.path}
              className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl transition-colors text-sm font-medium ${
                active
                  ? "bg-indigo-50 text-indigo-700"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
              }`}
            >
              <span className={active ? "text-indigo-600" : "text-slate-400"}>{link.icon}</span>
              <span>{link.label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Footer note */}
      <div className="p-4 border-t border-slate-100">
        <p className="text-[11px] text-slate-400 leading-relaxed">
          Reports are a probabilistic signal, not proof of misconduct.
        </p>
      </div>
    </aside>
  );
}
export { Sidebar };
