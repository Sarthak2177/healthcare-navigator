import React, { useState } from "react";
import { X, Star, MapPin, Shield, Building2, User, TrendingUp, IndianRupee, Activity } from "lucide-react";

export default function CompareDrawer({ hospitals, costByTier, onClose }) {
  if (!hospitals || hospitals.length < 2) return null;

  const fields = [
    { label: "Tier", render: (h) => <span className="capitalize">{h.tier}</span> },
    { label: "Rating", render: (h) => (
      <span className="flex items-center gap-1">
        <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
        {h.rating} <span className="text-slate-500 text-xs">({h.review_count?.toLocaleString()})</span>
      </span>
    )},
    { label: "Match Score", render: (h) => (
      <span className={`font-bold ${h.score >= 70 ? "text-emerald-400" : h.score >= 50 ? "text-amber-400" : "text-red-400"}`}>
        {h.score}/100
      </span>
    )},
    { label: "Distance", render: (h) => <span>{h.distance_km} km</span> },
    { label: "Beds", render: (h) => <span>{h.beds || "—"}</span> },
    { label: "NABH", render: (h) => h.nabh ? (
      <span className="text-emerald-400 flex items-center gap-1"><Shield className="w-3 h-3" /> Yes</span>
    ) : <span className="text-slate-500">No</span> },
    { label: "Procedures", render: (h) => <span>{h.procedure_volume?.toLocaleString() || "—"}</span> },
    { label: "Sentiment", render: (h) => {
      const s = h.sentiment_score || 0;
      return (
        <span className={`font-medium ${s >= 0.8 ? "text-emerald-400" : s >= 0.6 ? "text-amber-400" : "text-red-400"}`}>
          {s >= 0.8 ? "😊 Positive" : s >= 0.6 ? "😐 Neutral" : "😟 Mixed"}
        </span>
      );
    }},
    { label: "Cost Range", render: (h) => {
      const tier = costByTier?.[h.tier];
      return tier ? (
        <span className="text-indigo-300 font-semibold">
          ₹{tier.total_low_lakhs?.toFixed(1)}L – ₹{tier.total_high_lakhs?.toFixed(1)}L
        </span>
      ) : <span className="text-slate-500">—</span>;
    }},
    { label: "Top Doctor", render: (h) => {
      const doc = h.doctors?.[0];
      return doc ? (
        <div className="text-xs">
          <div className="font-medium text-white">{doc.name}</div>
          <div className="text-slate-500">{doc.degree?.split(",").slice(0, 2).join(", ")}</div>
        </div>
      ) : <span className="text-slate-500">—</span>;
    }},
    { label: "Review Highlights", render: (h) => {
      const highlights = h.review_highlights || [];
      return highlights.length > 0 ? (
        <div className="space-y-0.5">
          {highlights.slice(0, 2).map((r, i) => (
            <div key={i} className="text-xs text-slate-400 italic">"{r}"</div>
          ))}
        </div>
      ) : <span className="text-slate-500">—</span>;
    }},
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />

      {/* Drawer */}
      <div className="relative w-full max-w-4xl max-h-[85vh] overflow-y-auto glass-card m-4 slide-up">
        {/* Header */}
        <div className="sticky top-0 z-10 flex items-center justify-between px-6 py-4 border-b border-white/10 bg-slate-900/90 backdrop-blur-md rounded-t-2xl">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-500 flex items-center justify-center">
              <TrendingUp className="w-4 h-4 text-white" />
            </div>
            <h3 className="text-white font-semibold text-lg">Hospital Comparison</h3>
            <span className="text-xs text-slate-500 ml-2">{hospitals.length} hospitals selected</span>
          </div>
          <button id="close-compare" onClick={onClose} className="text-slate-400 hover:text-white transition-colors p-1">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Table */}
        <div className="p-4 sm:p-6">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th className="text-left text-xs text-slate-500 font-medium uppercase tracking-wider py-3 px-3 w-32">
                    Metric
                  </th>
                  {hospitals.map((h, i) => (
                    <th key={h.id} className="text-left py-3 px-3">
                      <div className="flex items-center gap-2">
                        <span className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-300 flex items-center justify-center text-xs font-bold">
                          {i + 1}
                        </span>
                        <span className="text-white font-semibold text-sm truncate max-w-[150px]">{h.name}</span>
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {fields.map((field, fi) => (
                  <tr key={fi} className={fi % 2 === 0 ? "bg-white/3" : ""}>
                    <td className="py-3 px-3 text-xs text-slate-400 font-medium">{field.label}</td>
                    {hospitals.map((h) => (
                      <td key={h.id} className="py-3 px-3 text-sm text-slate-300">
                        {field.render(h)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Score breakdown comparison */}
          <div className="mt-6">
            <h4 className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-3 flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-cyan-400" />
              Score Breakdown Comparison
            </h4>
            <div className="space-y-3">
              {["specialty_match", "rating", "proximity", "accreditation", "affordability"].map((key) => (
                <div key={key} className="space-y-1">
                  <div className="text-xs text-slate-500 capitalize">{key.replace("_", " ")}</div>
                  <div className="space-y-1">
                    {hospitals.map((h, i) => {
                      const val = h.score_breakdown?.[key] || 0;
                      const colors = [
                        "bg-gradient-to-r from-indigo-500 to-purple-500",
                        "bg-gradient-to-r from-cyan-500 to-blue-500",
                        "bg-gradient-to-r from-emerald-500 to-teal-500",
                      ];
                      return (
                        <div key={h.id} className="flex items-center gap-2">
                          <span className="text-[10px] text-slate-500 w-4 text-right">{i + 1}</span>
                          <div className="flex-1 h-2.5 bg-white/5 rounded-full overflow-hidden">
                            <div
                              className={`h-full rounded-full ${colors[i] || colors[0]} transition-all duration-700`}
                              style={{ width: `${val}%` }}
                            />
                          </div>
                          <span className="text-xs text-white font-medium w-8">{val}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
