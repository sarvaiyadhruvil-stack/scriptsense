import React from "react";
import { Link } from "react-router-dom";
import { BrainCircuit, ShieldAlert, Award, FileCheck2, BarChart3, Fingerprint } from "lucide-react";
import { Button } from "../components/common/Button";
import { useAuth } from "../hooks/useAuth";

export default function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col selection:bg-indigo-500 selection:text-white">
      {/* Top Navigation */}
      <header className="max-w-7xl mx-auto w-full px-6 py-6 flex items-center justify-between border-b border-slate-900">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-gradient-to-tr from-indigo-600 to-cyan-500 rounded-xl text-white">
            <BrainCircuit size={20} />
          </div>
          <span className="font-extrabold text-lg tracking-tight">ScriptSense</span>
        </div>
        
        <div>
          {user ? (
            <Link to={user.role === "teacher" ? "/teacher" : user.role === "admin" ? "/admin" : "/dashboard"}>
              <Button size="sm">Go to Dashboard</Button>
            </Link>
          ) : (
            <Link to="/login">
              <Button size="sm" variant="outline">Sign In</Button>
            </Link>
          )}
        </div>
      </header>
      
      {/* Hero Section */}
      <main className="flex-grow max-w-7xl mx-auto w-full px-6 py-20 flex flex-col items-center justify-center text-center">
        <div className="max-w-3xl">
          <span className="px-3 py-1 bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 rounded-full text-xs font-bold uppercase tracking-wider mb-6 inline-block">
            Next-Gen Academic Writing Integrity
          </span>
          <h2 className="text-4xl md:text-6xl font-extrabold text-slate-100 tracking-tight leading-tight mb-6">
            Linguistic intelligence beyond basic AI detection.
          </h2>
          <p className="text-slate-400 text-sm md:text-lg leading-relaxed mb-10 max-w-2xl mx-auto">
            Analyze writing authenticity, evaluate structural consistency, scan document OCR, and compare style deviation footprints against student writing profiles.
          </p>
          
          <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
            {user ? (
              <Link to={user.role === "teacher" ? "/teacher" : user.role === "admin" ? "/admin" : "/dashboard"}>
                <Button size="lg" className="w-48">Go to Dashboard</Button>
              </Link>
            ) : (
              <>
                <Link to="/register">
                  <Button size="lg" className="w-48">Get Started</Button>
                </Link>
                <Link to="/login">
                  <Button size="lg" variant="secondary" className="w-48">Sign In</Button>
                </Link>
              </>
            )}
          </div>
        </div>
        
        {/* Core Features Cards */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-8 mt-24 w-full">
          {/* Card 1 */}
          <div className="bg-slate-900/40 border border-slate-900 p-8 rounded-2xl text-left hover:border-slate-800 transition-all">
            <div className="p-3 bg-red-500/10 text-red-400 rounded-xl w-fit mb-6">
              <ShieldAlert size={24} />
            </div>
            <h3 className="text-lg font-bold text-slate-150 mb-3">
              Multi-Classifier Engine
            </h3>
            <p className="text-slate-400 text-xs md:text-sm leading-relaxed">
              Calculates probability scores by blending fine-tuned RoBERTa Transformer weights, GPT-2 perplexity analysis, and statistical heuristics.
            </p>
          </div>
          
          {/* Card 2 */}
          <div className="bg-slate-900/40 border border-slate-900 p-8 rounded-2xl text-left hover:border-slate-800 transition-all">
            <div className="p-3 bg-indigo-500/10 text-indigo-400 rounded-xl w-fit mb-6">
              <Fingerprint size={24} />
            </div>
            <h3 className="text-lg font-bold text-slate-150 mb-3">
              Linguistic Style Fingerprints
            </h3>
            <p className="text-slate-400 text-xs md:text-sm leading-relaxed">
              Creates TF-IDF style centroids of student writing. Highlights semantic, sentence length, and vocabulary deviation to flag style anomalies.
            </p>
          </div>
          
          {/* Card 3 */}
          <div className="bg-slate-900/40 border border-slate-900 p-8 rounded-2xl text-left hover:border-slate-800 transition-all">
            <div className="p-3 bg-cyan-500/10 text-cyan-400 rounded-xl w-fit mb-6">
              <BarChart3 size={24} />
            </div>
            <h3 className="text-lg font-bold text-slate-150 mb-3">
              Dashboard & PDF Reports
            </h3>
            <p className="text-slate-400 text-xs md:text-sm leading-relaxed">
              Generates instant PDF/DOCX explainable audit trails. Provides dedicated visual analytics for teachers to monitor student style evolution.
            </p>
          </div>
        </section>
      </main>
      
      {/* Footer */}
      <footer className="border-t border-slate-900 py-8 text-center text-xs text-slate-650 mt-auto">
        <p>© {new Date().getFullYear()} ScriptSense platform. All analysis is probability-based.</p>
      </footer>
    </div>
  );
}
