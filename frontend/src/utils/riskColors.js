export const getRiskColor = (aiScore) => {
  if (aiScore >= 70) {
    return {
      bg: "bg-red-500/10",
      text: "text-red-400",
      border: "border-red-500/20",
      hover: "hover:bg-red-500/15",
      hex: "#ef4444"
    };
  } else if (aiScore >= 40) {
    return {
      bg: "bg-amber-500/10",
      text: "text-amber-400",
      border: "border-amber-500/20",
      hover: "hover:bg-amber-500/15",
      hex: "#f59e0b"
    };
  } else {
    return {
      bg: "bg-emerald-500/10",
      text: "text-emerald-400",
      border: "border-emerald-500/20",
      hover: "hover:bg-emerald-500/15",
      hex: "#10b981"
    };
  }
};

export const getRiskLevelText = (aiScore) => {
  if (aiScore >= 70) return "High Risk";
  if (aiScore >= 40) return "Medium Risk";
  return "Low Risk";
};
