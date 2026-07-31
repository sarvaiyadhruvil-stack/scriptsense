import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { KeyRound, Mail, AlertCircle, BrainCircuit } from "lucide-react";
import { Button } from "../components/common/Button";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);
    try {
      await login(email, password);
      // Wait a moment for context to register the user state
      // The context check will complete and trigger navigations
      // Let's redirect dynamically based on what credentials they used
      if (email.includes("teacher")) {
        navigate("/teacher");
      } else if (email.includes("admin")) {
        navigate("/admin");
      } else {
        navigate("/dashboard");
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid email or password. Please verify your credentials.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleUseDemo = (demoType) => {
    if (demoType === "student") {
      setEmail("student@example.com");
      setPassword("Student@123");
    } else if (demoType === "teacher") {
      setEmail("teacher@example.com");
      setPassword("Teacher@123");
    } else {
      setEmail("admin@example.com");
      setPassword("Admin@123");
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 selection:bg-indigo-500 selection:text-white">
      <div className="w-full max-w-md">
        
        {/* Brand Header */}
        <div className="flex flex-col items-center mb-8 text-center">
          <div className="p-3 bg-gradient-to-tr from-indigo-600 to-cyan-500 rounded-2xl text-white shadow-xl shadow-indigo-600/10 mb-4">
            <BrainCircuit size={32} />
          </div>
          <h2 className="text-2xl font-black text-slate-100 tracking-tight">
            Welcome to ScriptSense
          </h2>
          <p className="text-xs text-slate-500 mt-1 uppercase font-bold tracking-widest">
            AI Writing Intelligence Platform
          </p>
        </div>

        {/* Login Card */}
        <div className="bg-slate-900/40 border border-slate-900/80 rounded-2xl p-8 shadow-2xl backdrop-blur-md">
          {error && (
            <div className="flex gap-2 p-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-xl text-xs mb-6">
              <AlertCircle size={16} className="flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase mb-2">
                Email Address
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                  <Mail size={16} />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="block w-full pl-10 pr-4 py-2.5 bg-slate-950 border border-slate-800 rounded-xl text-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-600 focus:border-transparent placeholder-slate-700"
                  placeholder="name@university.edu"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-400 uppercase mb-2">
                Password
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                  <KeyRound size={16} />
                </div>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="block w-full pl-10 pr-4 py-2.5 bg-slate-950 border border-slate-800 rounded-xl text-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-600 focus:border-transparent placeholder-slate-700"
                  placeholder="••••••••"
                />
              </div>
            </div>

            <Button
              type="submit"
              disabled={isLoading}
              className="w-full py-2.5 mt-2"
            >
              {isLoading ? "Signing In..." : "Sign In"}
            </Button>
          </form>

          {/* Demo Logins */}
          <div className="mt-8 pt-6 border-t border-slate-850">
            <p className="text-[10px] text-slate-500 text-center font-bold uppercase tracking-wider mb-3">
              Quick Demo Access
            </p>
            <div className="grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => handleUseDemo("student")}
                className="py-1.5 px-2 bg-slate-950 border border-slate-850 rounded-xl text-[10px] text-indigo-400 hover:text-indigo-300 font-semibold cursor-pointer text-center"
              >
                Student
              </button>
              <button
                type="button"
                onClick={() => handleUseDemo("teacher")}
                className="py-1.5 px-2 bg-slate-950 border border-slate-850 rounded-xl text-[10px] text-cyan-400 hover:text-cyan-300 font-semibold cursor-pointer text-center"
              >
                Teacher
              </button>
              <button
                type="button"
                onClick={() => handleUseDemo("admin")}
                className="py-1.5 px-2 bg-slate-950 border border-slate-850 rounded-xl text-[10px] text-purple-400 hover:text-purple-300 font-semibold cursor-pointer text-center"
              >
                Admin
              </button>
            </div>
          </div>
        </div>

        <div className="text-center mt-6">
          <p className="text-xs text-slate-500">
            Don't have an account?{" "}
            <Link to="/register" className="text-indigo-400 hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
