import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { User, Mail, KeyRound, AlertCircle, ShieldCheck } from "lucide-react";
import { Button } from "../components/common/Button";

export default function RegisterPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("student");
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setIsLoading(true);
    try {
      await register(name, email, password, role);
      alert("Account created. Please sign in with your credentials.");
      navigate("/login");
    } catch (err) {
      setError(err.response?.data?.detail || "Registration failed. This email may already be registered.");
    } finally {
      setIsLoading(false);
    }
  };

  const inputClass =
    "block w-full pl-10 pr-4 py-2.5 bg-white border border-slate-300 rounded-xl text-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-500 placeholder-slate-400";

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-6">
      <div className="w-full max-w-sm">
        <div className="flex flex-col items-center mb-8 text-center">
          <div className="p-3 bg-indigo-600 rounded-2xl text-white shadow-sm mb-4">
            <ShieldCheck size={28} />
          </div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">Create your account</h1>
          <p className="text-sm text-slate-500 mt-1">Academic Integrity Platform</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-7 shadow-sm">
          {error && (
            <div className="flex gap-2 p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl text-xs mb-5">
              <AlertCircle size={16} className="flex-shrink-0 mt-px" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Full name</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-400 pointer-events-none">
                  <User size={16} />
                </div>
                <input type="text" required value={name} onChange={(e) => setName(e.target.value)}
                  className={inputClass} placeholder="Your name" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Email address</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-400 pointer-events-none">
                  <Mail size={16} />
                </div>
                <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
                  className={inputClass} placeholder="name@university.edu" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Password</label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-400 pointer-events-none">
                  <KeyRound size={16} />
                </div>
                <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)}
                  className={inputClass} placeholder="Choose a password" />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Role</label>
              <div className="grid grid-cols-3 gap-2">
                {["student", "teacher", "admin"].map((r) => (
                  <label key={r}
                    className={`flex items-center justify-center py-2 border rounded-xl cursor-pointer text-xs font-semibold capitalize transition-colors select-none ${
                      role === r
                        ? "bg-indigo-600 border-indigo-600 text-white"
                        : "bg-white border-slate-300 text-slate-500 hover:border-slate-400"
                    }`}>
                    <input type="radio" name="role" value={r} checked={role === r}
                      onChange={() => setRole(r)} className="sr-only" />
                    {r}
                  </label>
                ))}
              </div>
            </div>

            <Button type="submit" disabled={isLoading} className="w-full py-2.5 mt-1">
              {isLoading ? "Creating account…" : "Create account"}
            </Button>
          </form>
        </div>

        <p className="text-center mt-5 text-sm text-slate-500">
          Already have an account?{" "}
          <Link to="/login" className="text-indigo-600 font-medium hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
