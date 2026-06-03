import React, { useState } from "react";
import { TrendingUp, AlertTriangle, Shield, ChevronDown, ChevronUp, Info, Activity } from "lucide-react";

function TierComparisonBar({ label, low, high, maxVal, color }) {
  const leftPct = (low / maxVal) * 100;
  const widthPct = ((high - low) / maxVal) * 100;

  return (
    <div className="mb-3">
      <div className="flex justify-between items-center mb-1">
        <span className="text-xs font-medium text-slate-300 capitalize">{label}</span>
        <span className="text-xs text-slate-400">₹{(low / 100000).toFixed(1)}L – ₹{(high / 100000).toFixed(1)}L</span>
      </div>
      <div className="h-3 bg-white/5 rounded-full relative overflow-hidden">
        <div
          className={`absolute h-full rounded-full ${color} transition-all duration-700`}
          style={{ left: `${leftPct}%`, width: `${Math.max(widthPct, 2)}%` }}
        />
      </div>
    </div>
  );
}

export default function CostCard({ costEstimate, costByTier, procedure, city }) {
  const [showDrivers, setShowDrivers] = useState(true);

  if (!costEstimate) return null;

  const est = costEstimate;
  const tiers = costByTier || {};

  // Max value for tier comparison
  const maxVal = Math.max(
    tiers.premium?.total_high_inr || 0,
    tiers.mid?.total_high_inr || 0,
    tiers.budget?.total_high_inr || 0,
    est.total_high_inr
  );

  // Confidence color
  const confColor = est.confidence >= 0.8 ? "text-emerald-400" : est.confidence >= 0.65 ? "text-amber-400" : "text-red-400";
  const confBg = est.confidence >= 0.8 ? "bg-emerald-500/15" : est.confidence >= 0.65 ? "bg-amber-500/15" : "bg-red-500/15";

  return (
    <div className="space-y-4 slide-up">
      {/* Main Cost Card */}
      <div className="glass-card p-6">
        <div className="flex items-start justify-between mb-6">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-teal-500 flex items-center justify-center">
                <TrendingUp className="w-4 h-4 text-white" />
              </div>
              <h3 className="text-white font-semibold text-lg">Cost Estimate</h3>
            </div>
            <p className="text-slate-400 text-sm mt-1">
              {procedure?.replace(/_/g, " ")} in {city} · {est.hospital_tier} tier
            </p>
          </div>

          {/* Confidence */}
          <div className={`${confBg} rounded-lg px-3 py-2 text-center`}>
            <div className={`text-lg font-bold ${confColor}`}>{Math.round(est.confidence * 100)}%</div>
            <div className="text-[10px] text-slate-500 font-medium">CONFIDENCE</div>
          </div>
        </div>

        {/* Main range */}
        <div className="bg-gradient-to-r from-indigo-500/10 to-cyan-500/10 border border-indigo-500/20 rounded-2xl p-5 mb-6">
          <div className="text-sm text-slate-400 mb-1">Total Estimated Range</div>
          <div className="text-3xl font-extrabold text-white">
            ₹{est.total_low_lakhs?.toFixed(1)}L <span className="text-slate-500 text-xl">–</span> ₹{est.total_high_lakhs?.toFixed(1)}L
          </div>
          <div className="flex items-center gap-4 mt-2 text-xs text-slate-500">
            <span>Stay: {est.avg_stay_days} days</span>
            <span>ICU risk: <span className={est.icu_risk === "high" ? "text-red-400" : est.icu_risk === "medium" ? "text-amber-400" : "text-emerald-400"}>{est.icu_risk}</span></span>
            <span>ICD-10: {est.icd10}</span>
            <span>CGHS ref: ₹{est.cghs_reference}L</span>
          </div>
        </div>

        {/* Component Breakdown */}
        <h4 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-1.5">
          <Activity className="w-4 h-4 text-cyan-400" /> Component Breakdown
        </h4>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-6">
          {Object.entries(est.breakdown_low_lakhs || {}).map(([key, lowVal]) => {
            const highVal = est.breakdown_high_lakhs?.[key] || lowVal;
            const colors = {
              procedure: "from-indigo-500 to-purple-500",
              stay: "from-cyan-500 to-blue-500",
              diagnostics: "from-amber-500 to-orange-500",
              medicines: "from-emerald-500 to-teal-500",
              contingency: "from-pink-500 to-rose-500",
            };
            return (
              <div key={key} className="glass-card p-3 hover:bg-white/6 transition-all">
                <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-1 capitalize">{key}</div>
                <div className="text-sm font-bold text-white">₹{lowVal.toFixed(2)}L – ₹{highVal.toFixed(2)}L</div>
                <div className="mt-2 h-1.5 bg-white/5 rounded-full overflow-hidden">
                  <div className={`h-full rounded-full bg-gradient-to-r ${colors[key] || "from-slate-500 to-slate-600"}`}
                    style={{ width: `${Math.min(100, (highVal / (est.total_high_lakhs || 1)) * 100)}%` }} />
                </div>
              </div>
            );
          })}
        </div>

        {/* Tier Comparison */}
        <h4 className="text-sm font-semibold text-slate-300 mb-3">Hospital Tier Comparison</h4>
        {tiers.premium && (
          <TierComparisonBar label="Premium" low={tiers.premium.total_low_inr} high={tiers.premium.total_high_inr} maxVal={maxVal} color="bg-gradient-to-r from-purple-500 to-purple-400" />
        )}
        {tiers.mid && (
          <TierComparisonBar label="Mid-Tier" low={tiers.mid.total_low_inr} high={tiers.mid.total_high_inr} maxVal={maxVal} color="bg-gradient-to-r from-blue-500 to-blue-400" />
        )}
        {tiers.budget && (
          <TierComparisonBar label="Budget" low={tiers.budget.total_low_inr} high={tiers.budget.total_high_inr} maxVal={maxVal} color="bg-gradient-to-r from-emerald-500 to-emerald-400" />
        )}
      </div>

      {/* Cost Drivers (SHAP-style) */}
      {est.drivers?.length > 0 && (
        <div className="glass-card p-5">
          <button onClick={() => setShowDrivers(!showDrivers)} className="w-full flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Info className="w-4 h-4 text-amber-400" />
              <h4 className="text-sm font-semibold text-white">Cost Drivers</h4>
              <span className="text-xs text-slate-500">(What's influencing the estimate)</span>
            </div>
            {showDrivers ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
          </button>
          {showDrivers && (
            <div className="space-y-2">
              {est.drivers.map((d, i) => (
                <div key={i} className="flex items-start gap-2 text-xs bg-white/3 rounded-lg p-2.5">
                  <span className="text-amber-400 mt-0.5">→</span>
                  <span className="text-slate-300">{d}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Comorbidity Adjustments */}
      {est.comorbidity_adjustments?.length > 0 && (
        <div className="glass-card p-5">
          <div className="flex items-center gap-2 mb-3">
            <AlertTriangle className="w-4 h-4 text-orange-400" />
            <h4 className="text-sm font-semibold text-white">Comorbidity Impact</h4>
          </div>
          <div className="space-y-2">
            {est.comorbidity_adjustments.map((c, i) => (
              <div key={i} className="flex items-start gap-3 glass-card p-3">
                <div className={`px-2 py-0.5 rounded text-xs font-bold shrink-0 ${
                  c.icu_risk === "high" ? "bg-red-500/20 text-red-300" :
                  c.icu_risk === "medium" ? "bg-amber-500/20 text-amber-300" :
                  "bg-emerald-500/20 text-emerald-300"
                }`}>
                  {c.icu_risk?.toUpperCase()} ICU
                </div>
                <div>
                  <div className="text-sm text-white font-medium capitalize">{c.condition}</div>
                  <div className="text-xs text-slate-400 mt-0.5">{c.note}</div>
                  <div className="text-xs text-orange-300 mt-1 font-medium">Cost impact: {c.cost_increase}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Disclaimer */}
      <div className="flex items-start gap-2 text-xs text-slate-500 px-2">
        <Shield className="w-3.5 h-3.5 text-amber-500/50 mt-0.5 shrink-0" />
        <span>Costs are CGHS-anchored estimates and may vary. This is for financial planning only — not a bill or quote.</span>
      </div>
    </div>
  );
}
