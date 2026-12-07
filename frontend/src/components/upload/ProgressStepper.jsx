import React from "react";
import { CheckCircle2, CircleDot, Loader2 } from "lucide-react";
import { motion } from "framer-motion";

export const ProgressStepper = ({ progress }) => {
  const steps = [
    { label: "Uploading and parsing the document", minProgress: 0 },
    { label: "Extracting eligible text", minProgress: 25 },
    { label: "Running the detection model", minProgress: 50 },
    { label: "Calibrating confidence and aggregating", minProgress: 75 },
    { label: "Preparing the report", minProgress: 95 },
  ];

  const getStepStatus = (index) => {
    const step = steps[index];
    const nextStep = steps[index + 1];
    if (progress >= (nextStep?.minProgress || 100)) return "completed";
    if (progress >= step.minProgress) return "active";
    return "pending";
  };

  return (
    <div className="space-y-4 max-w-md mx-auto">
      {steps.map((step, idx) => {
        const status = getStepStatus(idx);
        return (
          <div key={idx} className="flex items-center gap-3">
            <div className="flex-shrink-0">
              {status === "completed" ? (
                <CheckCircle2 className="text-emerald-500" size={20} />
              ) : status === "active" ? (
                <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 1.2, ease: "linear" }} className="text-indigo-600">
                  <Loader2 size={20} />
                </motion.div>
              ) : (
                <CircleDot className="text-slate-300" size={20} />
              )}
            </div>
            <p className={`text-sm ${
              status === "completed" ? "text-slate-400"
                : status === "active" ? "text-indigo-700 font-medium"
                : "text-slate-400"
            }`}>
              {step.label}
            </p>
          </div>
        );
      })}
    </div>
  );
};

export default ProgressStepper;
