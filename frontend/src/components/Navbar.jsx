import React from "react";
import { useAuth } from "../hooks/useAuth";
import { LogOut } from "lucide-react";

export default function Navbar() {
  const { user, logout } = useAuth();

  const initials = (user?.name || "?")
    .split(" ")
    .map((w) => w[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <header className="bg-white border-b border-slate-200 px-6 h-16 flex items-center justify-between">
      <div className="min-w-0">
        <p className="text-sm text-slate-500">
          Welcome back,{" "}
          <span className="font-semibold text-slate-900">{user?.name || "there"}</span>
        </p>
      </div>

      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2.5 pl-1 pr-3 py-1 rounded-full border border-slate-200 bg-slate-50">
          <div className="w-7 h-7 rounded-full bg-indigo-600 text-white text-[11px] font-bold flex items-center justify-center">
            {initials}
          </div>
          <span className="hidden sm:inline text-[11px] font-medium text-slate-500 capitalize">
            {user?.role}
          </span>
        </div>

        <button
          onClick={logout}
          className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-medium text-slate-600 hover:bg-slate-100 transition-colors cursor-pointer"
          title="Sign out"
        >
          <LogOut size={16} />
          <span className="hidden sm:inline">Sign out</span>
        </button>
      </div>
    </header>
  );
}
