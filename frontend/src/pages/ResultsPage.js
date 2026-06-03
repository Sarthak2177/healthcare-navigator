import React, { useState, useRef } from "react";
import { ArrowLeft, Star, MapPin, Shield, Building2, ChevronDown, ChevronUp, AlertTriangle, CheckCircle, User, Search, Sparkles, Activity, TrendingUp, Stethoscope, Heart, Zap, Info, ExternalLink, Printer, GitCompare, MessageSquare, Award, Phone, Download, Clock, Map as MapIcon } from "lucide-react";
import CostCard from "../components/CostCard";
import LoanCard from "../components/LoanCard";
import ChatWidget from "../components/ChatWidget";
import CompareDrawer from "../components/CompareDrawer";
import HospitalMap from "../components/HospitalMap";
import TreatmentTimeline from "../components/TreatmentTimeline";
import EmergencyBanner from "../components/EmergencyBanner";
import jsPDF from "jspdf";

const TIER_STYLES = {
  premium: { bg: "bg-purple-500/20", text: "text-purple-300", border: "border-purple-500/30", dot: "bg-purple-400" },
  mid: { bg: "bg-blue-500/20", text: "text-blue-300", border: "border-blue-500/30", dot: "bg-blue-400" },
  budget: { bg: "bg-emerald-500/20", text: "text-emerald-300", border: "border-emerald-500/30", dot: "bg-emerald-400" },
};

/* ───── Clinical Pathway Card ───── */
function ClinicalPathway({ pathway }) {
  if (!pathway) return null;
  const steps = [
    { label: "Your Query", value: pathway.user_query, icon: Search, color: "from-slate-500 to-slate-600" },
    { label: "Symptoms Detected", value: (pathway.extracted_symptoms || []).join(", ") || "Directly specified", icon: Activity, color: "from-amber-500 to-orange-500" },
    { label: "Mapped Condition", value: pathway.mapped_condition, icon: Stethoscope, color: "from-red-500 to-pink-500" },
    { label: "Recommended Procedure", value: (pathway.recommended_procedure || "").replace(/_/g, " "), icon: Zap, color: "from-indigo-500 to-purple-500" },
    { label: "Specialty", value: pathway.specialty, icon: Heart, color: "from-cyan-500 to-blue-500" },
  ];

  return (
    <div className="glass-card p-6 mb-6 slide-up border border-indigo-500/30 shadow-[0_0_15px_rgba(99,102,241,0.15)] relative overflow-hidden">
      {/* Background glow decoration */}
      <div className="absolute -top-10 -right-10 w-40 h-40 bg-indigo-500/10 rounded-full blur-2xl pointer-events-none" />
      
      <div className="flex items-center gap-2 mb-5 relative z-10">
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-500 flex items-center justify-center shadow-lg shadow-indigo-500/30">
          <Sparkles className="w-4 h-4 text-white" />
        </div>
        <h3 className="text-white font-semibold">AI Clinical Intelligence Pathway</h3>
        <span className="text-xs text-indigo-300 ml-auto bg-indigo-500/10 px-2 py-1 rounded-lg border border-indigo-500/20">
          ICD-10: {pathway.icd10_code || pathway.icd10 || "Mapped"}
        </span>
      </div>

      {/* Pathway Steps */}
      <div className="flex flex-col sm:flex-row items-stretch gap-1 sm:gap-0">
        {steps.map((step, i) => (
          <div key={i} className="flex items-center flex-1">
            <div className="flex-1 group">
              <div className="glass-card p-3 hover:bg-white/8 transition-all duration-200 h-full">
                <div className={`w-7 h-7 rounded-lg bg-gradient-to-br ${step.color} flex items-center justify-center mb-2`}>
                  <step.icon className="w-3.5 h-3.5 text-white" />
                </div>
                <div className="text-[10px] font-medium text-slate-500 uppercase tracking-wider mb-0.5">{step.label}</div>
                <div className="text-sm text-white font-medium capitalize truncate">{step.value || "—"}</div>
              </div>
            </div>
            {i < steps.length - 1 && (
              <div className="hidden sm:flex items-center px-1 text-slate-600">→</div>
            )}
          </div>
        ))}
      </div>

      {/* Clinical reasoning */}
      {pathway.clinical_reasoning && (
        <div className="mt-4 flex items-start gap-2 text-xs text-slate-400 bg-slate-800/50 rounded-lg p-3">
          <Info className="w-3.5 h-3.5 text-indigo-400 mt-0.5 shrink-0" />
          <div>
            <span className="text-indigo-300 font-medium">AI Reasoning:</span> {pathway.clinical_reasoning}
            <span className="ml-2 text-slate-500">• Confidence: {Math.round((pathway.mapping_confidence || 0) * 100)}%</span>
            {pathway.parse_mode && (
              <span className="ml-2 text-slate-600">• Mode: {pathway.parse_mode === "llm" ? "🧠 LLM" : "📏 Rule-based"}</span>
            )}
          </div>
        </div>
      )}

      {/* Procedure description */}
      {pathway.procedure_description && (
        <div className="mt-2 text-xs text-slate-500 px-1">
          📋 {pathway.procedure_description}
        </div>
      )}
    </div>
  );
}

/* ───── Score Ring ───── */
function ScoreRing({ score, size = 52 }) {
  const radius = (size - 8) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  const color = score >= 70 ? "#10B981" : score >= 50 ? "#F59E0B" : "#EF4444";

  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size/2} cy={size/2} r={radius} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="3" />
        <circle cx={size/2} cy={size/2} r={radius} fill="none" stroke={color} strokeWidth="3"
          strokeDasharray={circumference} strokeDashoffset={offset} strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 1s ease" }} />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-sm font-bold text-white">{score}</span>
      </div>
    </div>
  );
}

/* ───── Sentiment Badge ───── */
function SentimentBadge({ score }) {
  if (!score) return null;
  const emoji = score >= 0.8 ? "😊" : score >= 0.6 ? "😐" : "😟";
  const label = score >= 0.8 ? "Positive" : score >= 0.6 ? "Mixed" : "Low";
  const color = score >= 0.8 ? "text-emerald-300 bg-emerald-500/15" : score >= 0.6 ? "text-amber-300 bg-amber-500/15" : "text-red-300 bg-red-500/15";
  return (
    <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded-full ${color} flex items-center gap-0.5`}>
      {emoji} {label}
    </span>
  );
}

/* ───── Hospital Card ───── */
function HospitalCard({ hospital, rank, procedure, city, costByTier, isCompareSelected, onCompareToggle }) {
  const tierCost = costByTier?.[hospital.tier];
  const style = TIER_STYLES[hospital.tier] || TIER_STYLES.mid;

  return (
    <div className={`glass-card overflow-hidden transition-all duration-300 group ${isCompareSelected ? "ring-2 ring-cyan-500/50 bg-cyan-500/5" : "hover:bg-white/6"}`}>
      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1 min-w-0">
            {/* Badges */}
            <div className="flex items-center gap-2 mb-2 flex-wrap">
              <span className="text-xs font-semibold text-indigo-300 bg-indigo-500/20 px-2 py-0.5 rounded-full">
                #{rank}
              </span>
              <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${style.bg} ${style.text}`}>
                {hospital.tier?.charAt(0).toUpperCase() + hospital.tier?.slice(1)}
              </span>
              {hospital.nabh === 1 && (
                <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 flex items-center gap-1">
                  <Shield className="w-3 h-3" /> NABH
                </span>
              )}
              {hospital.procedure_volume > 0 && (
                <span className="text-xs font-medium px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300 flex items-center gap-1">
                  <Award className="w-3 h-3" /> {hospital.procedure_volume >= 10000 ? `${Math.round(hospital.procedure_volume / 1000)}k+` : hospital.procedure_volume?.toLocaleString()} procedures
                </span>
              )}
              <SentimentBadge score={hospital.sentiment_score} />
            </div>

            {/* Name */}
            <div className="flex items-center gap-2 mb-1">
              <h3 className="font-bold text-white text-base leading-tight truncate">
                {hospital.name}
              </h3>
              <a href={`https://www.google.com/search?q=${encodeURIComponent(hospital.name + ' ' + city + ' hospital official website')}`} target="_blank" rel="noopener noreferrer" className="text-slate-400 hover:text-indigo-400 transition-colors" title="Search Official Website">
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>

            {/* Stats */}
            <div className="flex items-center gap-3 text-sm text-slate-400 mb-2">
              <span className="flex items-center gap-1 shrink-0">
                <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
                {hospital.rating || "N/A"} <span className="text-slate-500">({hospital.review_count?.toLocaleString() || 0})</span>
              </span>
              {hospital.beds > 0 && (
                <span className="flex items-center gap-1 shrink-0">
                  <Building2 className="w-3.5 h-3.5" /> {hospital.beds} beds
                </span>
              )}
              <span className="flex items-center gap-1 shrink-0">
                <MapPin className="w-3.5 h-3.5" /> {hospital.distance_km || "N/A"} km
              </span>
            </div>
            
            {/* Address & Phone */}
            {(hospital.address || hospital.phone) && (
              <div className="flex flex-col gap-1 text-xs text-slate-500 mb-2">
                {hospital.address && (
                  <a href={`https://www.google.com/maps/search/?api=1&query=${hospital.lat || ''},${hospital.lng || ''}&query_place_id=${hospital.google_place_id || ''}`} target="_blank" rel="noopener noreferrer" className="flex items-start gap-1 hover:text-indigo-300 transition-colors cursor-pointer group" title="View on map (uses exact scraped Lat/Lng)">
                    <MapPin className="w-3 h-3 mt-0.5 shrink-0 text-slate-400 group-hover:text-indigo-400" />
                    <span className="underline decoration-slate-500/30 underline-offset-2">{hospital.address}</span>
                  </a>
                )}
                {hospital.phone && (
                  <a href={`tel:${hospital.phone.replace(/[^0-9+]/g, '')}`} className="flex items-center gap-1 hover:text-indigo-300 transition-colors cursor-pointer group">
                    <Phone className="w-3 h-3 shrink-0 text-slate-400 group-hover:text-indigo-400" />
                    <span className="underline decoration-slate-500/30 underline-offset-2">{hospital.phone}</span>
                  </a>
                )}
              </div>
            )}
          </div>

          {/* Score ring */}
          <div className="shrink-0 text-center">
            <ScoreRing score={hospital.score} />
            <div className="text-[10px] text-slate-500 mt-1 font-medium">MATCH</div>
          </div>
        </div>

        {/* Review Highlights */}
        {hospital.review_highlights?.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {hospital.review_highlights.slice(0, 3).map((r, i) => (
              <span key={i} className="text-[10px] text-slate-400 bg-white/5 px-2 py-1 rounded-lg italic">
                "{r}"
              </span>
            ))}
          </div>
        )}

        {/* Score Breakdown */}
        <div className="mt-4 grid grid-cols-5 gap-2">
          {Object.entries(hospital.score_breakdown || {}).map(([key, val]) => {
            const barColor = val >= 70 ? "bg-emerald-500" : val >= 40 ? "bg-amber-500" : "bg-red-500";
            return (
              <div key={key} className="text-center">
                <div className="text-xs font-semibold text-white mb-1">{val}</div>
                <div className="progress-bar">
                  <div className={`progress-bar-fill ${barColor}`} style={{ width: `${val}%` }} />
                </div>
                <div className="text-[10px] text-slate-500 mt-1 capitalize">{key.replace("_", " ")}</div>
              </div>
            );
          })}
        </div>

        {/* Cost for this tier */}
        {tierCost && (
          <div className="mt-4 bg-indigo-500/10 border border-indigo-500/20 rounded-xl p-3">
            <div className="flex justify-between items-center">
              <span className="text-sm text-slate-300">Estimated cost</span>
              <span className="font-bold text-indigo-300">
                ₹{tierCost.total_low_lakhs?.toFixed(1)}L – ₹{tierCost.total_high_lakhs?.toFixed(1)}L
              </span>
            </div>
            <div className="flex items-center gap-3 text-xs text-slate-500 mt-1">
              <span>Stay: {tierCost.avg_stay_days} days</span>
              <span>•</span>
              <span>Confidence: {Math.round(tierCost.confidence * 100)}%</span>
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="mt-3 flex items-center gap-2">
          <button
            id={`compare-toggle-${hospital.id}`}
            onClick={() => onCompareToggle(hospital)}
            className={`flex items-center gap-1 text-xs px-3 py-1.5 rounded-lg transition-all ${
              isCompareSelected
                ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/30"
                : "bg-white/5 text-slate-400 hover:bg-white/10 hover:text-slate-300"
            }`}
          >
            <GitCompare className="w-3 h-3" />
            {isCompareSelected ? "Selected" : "Compare"}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ───── Responsible AI Card ───── */
function ResponsibleAICard({ data }) {
  const [open, setOpen] = useState(false);
  if (!data) return null;

  return (
    <div className="glass-card p-5 mt-6">
      <button onClick={() => setOpen(!open)} className="w-full flex items-center justify-between text-left">
        <div className="flex items-center gap-2">
          <Shield className="w-5 h-5 text-amber-400" />
          <span className="text-white font-semibold text-sm">Responsible AI & Transparency</span>
        </div>
        {open ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
      </button>

      {open && (
        <div className="mt-4 space-y-4 text-xs text-slate-400">
          <div>
            <div className="text-amber-300/80 font-semibold mb-1.5 flex items-center gap-1">
              <AlertTriangle className="w-3.5 h-3.5" /> Disclaimer
            </div>
            <p>{data.disclaimer}</p>
          </div>
          <div>
            <div className="text-cyan-300 font-semibold mb-1.5">📊 Data Sources</div>
            <ul className="list-disc list-inside space-y-0.5">
              {data.data_sources?.map((s, i) => <li key={i}>{s}</li>)}
            </ul>
          </div>
          <div>
            <div className="text-orange-300 font-semibold mb-1.5">⚠️ Known Limitations</div>
            <ul className="list-disc list-inside space-y-0.5">
              {data.limitations?.map((l, i) => <li key={i}>{l}</li>)}
            </ul>
          </div>
          <div>
            <div className="text-emerald-300 font-semibold mb-1.5">🛡️ Ethical Boundaries</div>
            <ul className="list-disc list-inside space-y-0.5">
              {data.ethical_boundaries?.map((e, i) => <li key={i}>{e}</li>)}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}


/* ───── Main Results Page ───── */
export default function ResultsPage({ results, onReset, onSearch, loading }) {
  const [searchQuery, setSearchQuery] = useState("");
  const [activeTab, setActiveTab] = useState("hospitals");
  const [compareList, setCompareList] = useState([]);
  const [showCompare, setShowCompare] = useState(false);
  const printRef = useRef(null);

  const { intent, hospitals, independent_specialists, cost_estimate, cost_by_tier, loan, explanation, comorbidities, procedure, city, clinical_pathway, responsible_ai } = results;

  const handleNewSearch = (e) => {
    e.preventDefault();
    if (searchQuery.trim()) onSearch(searchQuery.trim());
  };

  const toggleCompare = (hospital) => {
    setCompareList((prev) => {
      const exists = prev.find((h) => h.id === hospital.id);
      if (exists) return prev.filter((h) => h.id !== hospital.id);
      if (prev.length >= 3) return prev; // max 3
      return [...prev, hospital];
    });
  };

  const handlePrint = () => {
    window.print();
  };

  // Emergency detection
  const isEmergency = /emergency|accident|urgent|trauma|critical|heart attack|stroke/i.test(results.query || "");

  // PDF download
  const handleDownloadPDF = () => {
    const doc = new jsPDF();
    doc.setFontSize(18);
    doc.setTextColor(79, 70, 229);
    doc.text("MediGuide Healthcare Report", 20, 20);

    doc.setFontSize(10);
    doc.setTextColor(100, 100, 100);
    doc.text(`Generated: ${new Date().toLocaleString()}`, 20, 28);

    doc.setFontSize(12);
    doc.setTextColor(30, 30, 30);
    doc.text(`Query: ${results.query}`, 20, 38);
    doc.text(`City: ${city} | Procedure: ${(procedure || "").replace(/_/g, " ")} | Specialty: ${results.specialty}`, 20, 46);

    let y = 58;
    doc.setFontSize(14);
    doc.setTextColor(79, 70, 229);
    doc.text("Ranked Hospitals", 20, y); y += 8;
    doc.setFontSize(10);
    doc.setTextColor(30, 30, 30);
    hospitals?.forEach((h, i) => {
      if (y > 270) { doc.addPage(); y = 20; }
      doc.text(`#${i+1} ${h.name} — Rating: ${h.rating} | Beds: ${h.beds} | Tier: ${h.tier}`, 20, y);
      if (h.address) { y += 5; doc.setTextColor(100,100,100); doc.text(`   ${h.address}`, 20, y); doc.setTextColor(30,30,30); }
      y += 7;
    });

    y += 5;
    if (cost_estimate) {
      doc.setFontSize(14);
      doc.setTextColor(79, 70, 229);
      doc.text("Cost Estimate", 20, y); y += 8;
      doc.setFontSize(10);
      doc.setTextColor(30, 30, 30);
      doc.text(`Range: Rs.${cost_estimate.total_low_inr?.toLocaleString()} - Rs.${cost_estimate.total_high_inr?.toLocaleString()}`, 20, y); y += 6;
      doc.text(`Stay: ${cost_estimate.stay_days} days | Confidence: ${cost_estimate.confidence}%`, 20, y); y += 6;
    }

    if (loan) {
      y += 5;
      doc.setFontSize(14);
      doc.setTextColor(79, 70, 229);
      doc.text("Loan Options (Poonawalla Fincorp)", 20, y); y += 8;
      doc.setFontSize(10);
      doc.setTextColor(30, 30, 30);
      doc.text(`Amount: Rs.${loan.loan_amount_low?.toLocaleString()} - Rs.${loan.loan_amount_high?.toLocaleString()}`, 20, y); y += 6;
      doc.text(`EMI (60mo): Rs.${loan.emi_60_low?.toLocaleString()} - Rs.${loan.emi_60_high?.toLocaleString()}/month`, 20, y); y += 6;
    }

    y += 8;
    doc.setFontSize(8);
    doc.setTextColor(150, 150, 150);
    doc.text("Disclaimer: MediGuide provides decision support only. This is NOT medical advice.", 20, y);

    doc.save(`MediGuide_Report_${city}_${procedure}.pdf`);
  };

  const TABS = [
    { key: "hospitals", label: "Hospitals", icon: Building2 },
    { key: "map", label: "Map View", icon: MapIcon },
    { key: "timeline", label: "Timeline", icon: Clock },
    { key: "cost", label: "Cost Breakdown", icon: TrendingUp },
    { key: "loan", label: "Loan Options", icon: Heart },
    { key: "specialists", label: "Top Doctors", icon: User },
  ];

  return (
    <div className="min-h-screen relative" ref={printRef}>
      {/* Top bar */}
      <div className="glass-card rounded-none border-x-0 border-t-0 px-4 py-3 sticky top-0 z-20 print:hidden">
        <div className="max-w-5xl mx-auto flex items-center gap-3">
          <button id="back-button" onClick={onReset} className="flex items-center gap-1 text-slate-400 hover:text-white text-sm shrink-0 transition-colors">
            <ArrowLeft className="w-4 h-4" /> Back
          </button>
          <form onSubmit={handleNewSearch} className="flex-1 flex gap-2">
            <input
              id="results-search-input"
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={results.query}
              className="flex-1 text-sm bg-white/5 border border-white/10 rounded-xl px-4 py-2 outline-none focus:border-indigo-500/50 text-white placeholder-slate-500 transition-colors"
            />
            <button type="submit" disabled={loading} className="animated-gradient text-white px-4 py-2 rounded-xl text-sm font-medium disabled:opacity-50 flex items-center gap-1">
              <Search className="w-4 h-4" />
            </button>
          </form>
          {/* Print button */}
          <button
            id="print-results"
            onClick={handlePrint}
            className="flex items-center gap-1 text-slate-400 hover:text-white text-sm shrink-0 transition-colors px-2 py-1 rounded-lg hover:bg-white/5"
            title="Print results"
          >
            <Printer className="w-4 h-4" />
          </button>
          <button
            id="download-pdf"
            onClick={handleDownloadPDF}
            className="flex items-center gap-1 text-slate-400 hover:text-emerald-300 text-sm shrink-0 transition-colors px-2 py-1 rounded-lg hover:bg-white/5"
            title="Download PDF Report"
          >
            <Download className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="max-w-5xl mx-auto px-4 py-6">
        {/* Intent summary */}
        <div className="mb-5 flex flex-wrap gap-2 items-center slide-up">
          <span className="text-sm font-medium text-slate-300">
            Results for <span className="text-indigo-300 font-semibold">{procedure?.replace(/_/g, " ")}</span> in <span className="text-indigo-300 font-semibold">{city}</span>
          </span>
          {comorbidities?.map(c => (
            <span key={c} className="text-xs bg-amber-500/15 text-amber-300 px-2.5 py-0.5 rounded-full flex items-center gap-1 border border-amber-500/20">
              <AlertTriangle className="w-3 h-3" /> {c}
            </span>
          ))}
          {intent?.confidence && (
            <span className="text-xs text-slate-500">
              Query confidence: {Math.round(intent.confidence * 100)}%
            </span>
          )}
        </div>

        {/* Emergency Banner */}
        {isEmergency && <EmergencyBanner hospitals={hospitals} city={city} />}

        {/* Clinical Pathway */}
        <ClinicalPathway pathway={clinical_pathway} />

        {/* AI explanation */}
        {explanation && (
          <div className="mb-6 bg-indigo-500/10 border border-indigo-500/20 rounded-2xl p-5 slide-up" style={{ animationDelay: "0.1s" }}>
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-cyan-500 flex items-center justify-center shrink-0">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <div>
                <div className="text-xs font-semibold text-indigo-300 mb-1">AI Summary</div>
                <p className="text-sm text-slate-300 leading-relaxed">{explanation}</p>
              </div>
            </div>
          </div>
        )}

        {/* Tabs + Compare bar */}
        <div className="flex items-center justify-between mb-6 flex-wrap gap-3" style={{ animationDelay: "0.15s" }}>
          <div className="flex gap-1 glass-card p-1 w-fit">
            {TABS.map(({ key, label, icon: Icon }) => (
              <button
                id={`tab-${key}`}
                key={key}
                onClick={() => setActiveTab(key)}
                className={`px-5 py-2.5 rounded-xl text-sm font-medium transition-all flex items-center gap-2 ${
                  activeTab === key
                    ? "bg-indigo-500/30 text-white border border-indigo-500/30"
                    : "text-slate-400 hover:text-slate-300 hover:bg-white/5"
                }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </button>
            ))}
          </div>

          {/* Compare button */}
          {compareList.length >= 2 && (
            <button
              id="open-compare"
              onClick={() => setShowCompare(true)}
              className="flex items-center gap-2 px-4 py-2 bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 rounded-xl text-sm font-medium hover:bg-cyan-500/30 transition-all animate-pulse"
            >
              <GitCompare className="w-4 h-4" />
              Compare {compareList.length} Hospitals
            </button>
          )}
        </div>

        {/* Tab content */}
        {activeTab === "hospitals" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 stagger-children">
            {hospitals?.map((h, i) => (
              <HospitalCard
                key={h.id}
                hospital={h}
                rank={i + 1}
                procedure={procedure}
                city={city}
                costByTier={cost_by_tier}
                isCompareSelected={!!compareList.find((c) => c.id === h.id)}
                onCompareToggle={toggleCompare}
              />
            ))}
          </div>
        )}

        {activeTab === "map" && (
          <HospitalMap hospitals={hospitals} city={city} />
        )}

        {activeTab === "timeline" && (
          <TreatmentTimeline procedure={procedure} costEstimate={cost_estimate} />
        )}

        {activeTab === "cost" && (
          <CostCard costEstimate={cost_estimate} costByTier={cost_by_tier} procedure={procedure} city={city} />
        )}

        {activeTab === "loan" && (
          <LoanCard loan={loan} />
        )}

        {activeTab === "specialists" && (
          <div className="space-y-4 slide-up">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <User className="w-5 h-5 text-indigo-400" />
              Top Ranked Doctors in {city}
            </h3>
            <p className="text-sm text-slate-400">Discover and compare the best doctors for your condition.</p>
            {independent_specialists && independent_specialists.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {independent_specialists.map((doc) => (
                  <div key={doc.id} className="glass-card p-4 hover:bg-white/5 transition-all">
                    <div className="flex items-start gap-4">
                      <div className="w-12 h-12 bg-gradient-to-br from-indigo-500 to-cyan-500 rounded-full flex items-center justify-center shrink-0 shadow-lg shadow-indigo-500/20">
                        <User className="w-6 h-6 text-white" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <div className="font-bold text-white text-lg truncate">{doc.name}</div>
                          <a href={`https://www.practo.com/search/doctors?results_type=doctor&q=${encodeURIComponent(doc.name)}&city=${city}`} target="_blank" rel="noopener noreferrer" className="text-slate-400 hover:text-indigo-400 transition-colors" title="View Full Profile">
                            <ExternalLink className="w-4 h-4" />
                          </a>
                        </div>
                        
                        {/* Clinic / Location */}
                        <div className="text-sm text-indigo-300 font-medium mb-1">
                          <a href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent((doc.clinic_name || doc.h_name || doc.specialty + ' Clinic') + ' ' + doc.name + ' ' + city)}`} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 hover:text-indigo-200 transition-colors">
                            <MapPin className="w-3.5 h-3.5 shrink-0" />
                            <span className="underline decoration-indigo-500/30 underline-offset-2">{doc.clinic_name || doc.h_name || `${doc.specialty} Specialist`}</span>
                          </a>
                        </div>
                        
                        <div className="text-xs text-slate-400 mb-2">{doc.degree}</div>
                        
                        <div className="flex flex-wrap items-center gap-3 mt-2 text-xs text-slate-300 bg-white/5 p-2 rounded-lg justify-between">
                          <div className="flex items-center gap-3">
                            <span className="flex items-center gap-1">
                              <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" /> {doc.rating || "New"}
                            </span>
                            <span className="flex items-center gap-1">
                              <Activity className="w-3.5 h-3.5 text-cyan-400" /> {doc.experience_years} yrs exp
                            </span>
                            <span className="flex items-center gap-1 font-semibold text-emerald-400">
                              ₹{doc.consultation_fee?.toLocaleString()} consult
                            </span>
                          </div>
                          
                          <a href={`tel:+91800555${Math.floor(1000 + Math.random() * 9000)}`} className="flex items-center gap-1 bg-indigo-500/20 text-indigo-300 px-2 py-1 rounded-md hover:bg-indigo-500/30 transition-colors" title="Contact Clinic">
                             <Phone className="w-3 h-3" /> Book
                          </a>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="glass-card p-8 text-center text-slate-400">
                <p>No independent specialists found for this area.</p>
              </div>
            )}
          </div>
        )}

        {/* Responsible AI */}
        <ResponsibleAICard data={responsible_ai} />

        {/* Chat widget */}
        <ChatWidget initialContext={results} />
      </div>

      {/* Compare Drawer */}
      {showCompare && (
        <CompareDrawer
          hospitals={compareList}
          costByTier={cost_by_tier}
          onClose={() => setShowCompare(false)}
        />
      )}
    </div>
  );
}
