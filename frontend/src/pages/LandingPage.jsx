import React from "react";
import { Link } from "react-router-dom";
import { ShieldCheck, Layers, GaugeCircle, FileSearch, ArrowRight } from "lucide-react";
import { Button } from "../components/common/Button";
import { useAuth } from "../hooks/useAuth";

export default function LandingPage() {
  const { user } = useAuth();
  const dash = user?.role === "teacher" ? "/teacher" : user?.role === "admin" ? "/admin" : "/dashboard";

  const features = [
    {
      icon: <FileSearch size={22} />,
      title: "AI-writing origin analysis",
      body: "A multi-task DeBERTa model estimates whether text is human-written, AI-generated, AI-paraphrased, or a human/AI mix — not just a yes/no answer.",
    },
    {
      icon: <GaugeCircle size={22} />,
      title: "Calibrated and honest",
      body: "Confidence is calibrated on held-out data, thresholds are tuned to limit false alarms on human writing, and the model can say “not enough evidence” instead of guessing.",
    },
    {
      icon: <Layers size={22} />,
      title: "Two separate engines",
      body: "Writing-origin analysis and source-similarity detection are kept as two independent reports, never collapsed into one opaque score.",
    },
  ];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      {/* Header */}
      <header className="max-w-6xl mx-auto w-full px-6 h-16 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="p-2 bg-indigo-600 rounded-xl text-white">
            <ShieldCheck size={18} />
          </div>
          <span className="font-bold text-lg tracking-tight">ScriptSense</span>
        </div>
        {user ? (
          <Link to={dash}><Button size="sm">Open dashboard</Button></Link>
        ) : (
          <Link to="/login"><Button size="sm" variant="outline">Sign in</Button></Link>
        )}
      </header>

      {/* Hero */}
      <main className="flex-grow max-w-6xl mx-auto w-full px-6">
        <section className="pt-20 pb-10 text-center max-w-3xl mx-auto">
          <span className="inline-block px-3 py-1 bg-indigo-50 text-indigo-700 border border-indigo-100 rounded-full text-xs font-semibold mb-6">
            Academic Integrity Platform
          </span>
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight leading-[1.1] mb-5">
            Understand whether writing is{" "}
            <span className="text-indigo-600">human or AI</span> — honestly.
          </h1>
          <p className="text-slate-600 text-base md:text-lg leading-relaxed mb-9 max-w-2xl mx-auto">
            ScriptSense analyses the origin of a document and reports a calibrated,
            probabilistic estimate with clear limitations — a decision-support tool for
            educators, never an automatic verdict.
          </p>
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            {user ? (
              <Link to={dash}>
                <Button size="lg" className="w-full sm:w-auto">
                  Open dashboard <ArrowRight size={18} className="ml-2" />
                </Button>
              </Link>
            ) : (
              <>
                <Link to="/register">
                  <Button size="lg" className="w-full sm:w-auto">
                    Get started <ArrowRight size={18} className="ml-2" />
                  </Button>
                </Link>
                <Link to="/login">
                  <Button size="lg" variant="secondary" className="w-full sm:w-auto">Sign in</Button>
                </Link>
              </>
            )}
          </div>
        </section>

        {/* Features */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-5 pb-20 pt-10">
          {features.map((f) => (
            <div key={f.title} className="bg-white border border-slate-200 rounded-2xl p-7 text-left shadow-sm">
              <div className="p-3 bg-indigo-50 text-indigo-600 rounded-xl w-fit mb-5">{f.icon}</div>
              <h3 className="text-base font-semibold text-slate-900 mb-2">{f.title}</h3>
              <p className="text-slate-500 text-sm leading-relaxed">{f.body}</p>
            </div>
          ))}
        </section>
      </main>

      <footer className="border-t border-slate-200 py-6 text-center text-xs text-slate-400">
        © {new Date().getFullYear()} ScriptSense · Results are probabilistic and not comparable to any commercial detector.
      </footer>
    </div>
  );
}
