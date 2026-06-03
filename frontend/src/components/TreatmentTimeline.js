import React from "react";
import { ClipboardList, BedDouble, Scissors, HeartPulse, Activity, Home } from "lucide-react";

const PHASE_CONFIG = [
  { key: "pre_admission", label: "Pre-Admission", sublabel: "Tests & Workup", icon: ClipboardList, color: "from-blue-500 to-cyan-500", days: "1-2 days" },
  { key: "admission", label: "Admission", sublabel: "Check-in & Prep", icon: BedDouble, color: "from-indigo-500 to-purple-500", days: "Day 1" },
  { key: "surgery", label: "Procedure", sublabel: "Operation / Treatment", icon: Scissors, color: "from-red-500 to-pink-500", days: "Day 2" },
  { key: "icu", label: "ICU / HDU", sublabel: "Critical Monitoring", icon: HeartPulse, color: "from-amber-500 to-orange-500", days: "1-3 days" },
  { key: "recovery", label: "Recovery", sublabel: "Ward Stay", icon: Activity, color: "from-emerald-500 to-teal-500", days: "2-4 days" },
  { key: "discharge", label: "Discharge", sublabel: "Follow-up Plan", icon: Home, color: "from-cyan-500 to-blue-500", days: "Day 7" },
];

export default function TreatmentTimeline({ procedure, costEstimate }) {
  const stayDays = costEstimate?.stay_days || 7;
  const components = costEstimate?.components || {};

  // Map cost components to phases
  const phaseWithCosts = PHASE_CONFIG.map((phase) => {
    let cost = null;
    if (phase.key === "pre_admission") cost = components["Pre-op tests"] || components["pre_op_tests"];
    if (phase.key === "surgery") cost = components["Surgeon fee"] || components["surgeon_fee"];
    if (phase.key === "icu") cost = components["ICU charges"] || components["icu_charges"];
    if (phase.key === "recovery") cost = components["Room charges"] || components["room_charges"];
    if (phase.key === "discharge") cost = components["Medicines"] || components["medicines"];
    return { ...phase, cost };
  });

  return (
    <div className="slide-up">
      <h3 className="text-lg font-bold text-white mb-1 flex items-center gap-2">
        ⏱️ Treatment Journey Timeline
      </h3>
      <p className="text-sm text-slate-400 mb-5">
        Estimated stay: <span className="text-indigo-300 font-semibold">{stayDays} days</span> for{" "}
        <span className="text-indigo-300 font-semibold">{(procedure || "").replace(/_/g, " ")}</span>
      </p>

      {/* Desktop: Horizontal Timeline */}
      <div className="hidden md:flex items-start justify-between gap-2 relative mb-6">
        {/* Connecting line */}
        <div className="absolute top-6 left-8 right-8 h-0.5 bg-gradient-to-r from-blue-500 via-purple-500 via-red-500 via-amber-500 to-emerald-500 opacity-30" />

        {phaseWithCosts.map((phase, i) => {
          const Icon = phase.icon;
          return (
            <div key={phase.key} className="flex flex-col items-center text-center relative z-10 flex-1 group"
              style={{ animationDelay: `${i * 0.1}s` }}>
              <div className={`w-12 h-12 rounded-full bg-gradient-to-br ${phase.color} flex items-center justify-center shadow-lg mb-2 group-hover:scale-110 transition-transform`}>
                <Icon className="w-5 h-5 text-white" />
              </div>
              <div className="text-xs font-bold text-white">{phase.label}</div>
              <div className="text-[10px] text-slate-500">{phase.sublabel}</div>
              <div className="text-[10px] text-indigo-300 mt-1">{phase.days}</div>
              {phase.cost && (
                <div className="text-[10px] text-emerald-400 font-semibold mt-1">
                  ₹{(phase.cost / 1000).toFixed(0)}K
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Mobile: Vertical Timeline */}
      <div className="md:hidden space-y-3">
        {phaseWithCosts.map((phase, i) => {
          const Icon = phase.icon;
          return (
            <div key={phase.key} className="flex items-center gap-4 glass-card p-3">
              <div className={`w-10 h-10 rounded-full bg-gradient-to-br ${phase.color} flex items-center justify-center shrink-0`}>
                <Icon className="w-4 h-4 text-white" />
              </div>
              <div className="flex-1">
                <div className="text-sm font-bold text-white">{phase.label}</div>
                <div className="text-xs text-slate-500">{phase.sublabel} · {phase.days}</div>
              </div>
              {phase.cost && (
                <div className="text-xs text-emerald-400 font-semibold">₹{(phase.cost / 1000).toFixed(0)}K</div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
