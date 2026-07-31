import React, { useEffect, useState } from "react";
import { CheckCircle2, CircleDot, RefreshCw } from "lucide-react";
import { motion } from "framer-motion";

export const ProgressStepper = ({ progress }) => {
  const steps = [
    { label: "Reading file & checking permissions", minProgress: 0 },
    { label: "Extracting text & running OCR scans", minProgress: 25 },
    { label: "Performing grammar & dialect pre-processing", minProgress: 50 },
    { label: "Scoring with RoBERTa & GPT-2 perplexity models", minProgress: 75 },
    { label: "Compiling statistical patterns & generating report", minProgress: 95 }
  ];

  const getStepStatus = (index) => {
    const step = steps[index];
    const nextStep = steps[index + 1];
    
    if (progress >= (nextStep?.minProgress || 100)) {
      return "completed";
    }
    if (progress >= step.minProgress) {
      return "active";
    }
    return "pending";
  };

  return (
    <div className="space-y-5 max-w-md mx-auto">
      {steps.map((step, idx) => {
        const status = getStepStatus(idx);
        
        return (
          <div key={idx} className="flex items-center gap-4">
            <div className="flex-shrink-0">
              {status === "completed" ? (
                <CheckCircle2 className="text-emerald-500" size={20} />
              ) : status === "active" ? (
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ repeat: Infinity, duration: 2, ease: "linear" }}
                  className="text-indigo-400"
                >
                  <RefreshCw size={20} />
                </motion.div>
              ) : (
                <CircleDot className="text-slate-700" size={20} />
              )}
            </div>
            
            <div className="flex-grow">
              <p className={`text-sm font-medium ${
                status === "completed" 
                  ? "text-slate-400 line-through" 
                  : status === "active" 
                  ? "text-indigo-400 font-semibold" 
                  : "text-slate-600"
              }`}>
                {step.label}
              </p>
            </div>
          </div>
        );
      })}
    </div>
  );
};
export default ProgressStepper;
