import React, { useState } from "react";
import { Search, MapPin, Heart, Stethoscope, IndianRupee, Sparkles, Activity, Shield, TrendingUp, Zap, ChevronDown, ChevronUp, User, Sliders } from "lucide-react";

const EXAMPLE_QUERIES = [
  { text: "Knee replacement surgery in Pune under 3 lakhs", icon: "🦴" },
  { text: "Best heart hospital in Mumbai for bypass surgery", icon: "❤️" },
  { text: "Cancer treatment in Delhi, patient has diabetes", icon: "🎗️" },
  { text: "Angioplasty near Nagpur, 65 year old with hypertension", icon: "🫀" },
  { text: "Spine surgery in Bangalore, budget 4 lakhs", icon: "🩻" },
  { text: "Affordable laparoscopy in Pune", icon: "🏥" },
];

const FEATURES = [
  {
    icon: Activity,
    title: "Clinical Pathway Mapping",
    desc: "Symptoms → Condition → Procedure using ICD-10 & SNOMED CT standards",
    gradient: "from-indigo-500 to-purple-500",
  },
  {
    icon: TrendingUp,
    title: "Transparent Ranking",
    desc: "Hospitals scored across 5 dimensions with full breakdown visibility",
    gradient: "from-cyan-500 to-blue-500",
  },
  {
    icon: IndianRupee,
    title: "CGHS-Anchored Costs",
    desc: "Component-level cost breakdown tied to official government rate schedules",
    gradient: "from-emerald-500 to-teal-500",
  },
  {
    icon: Shield,
    title: "Comorbidity-Aware",
    desc: "Diabetes, hypertension & more factored into cost and risk estimates",
    gradient: "from-amber-500 to-orange-500",
  },
  {
    icon: Heart,
    title: "Loan Pre-Qualification",
    desc: "Instant EMI options from ₹5,000/month. Close the care-to-finance loop",
    gradient: "from-pink-500 to-rose-500",
  },
  {
    icon: Zap,
    title: "AI-Powered Intelligence",
    desc: "LLaMA 3 NLU parses natural language into structured clinical queries",
    gradient: "from-violet-500 to-indigo-500",
  },
];

const COMORBIDITY_OPTIONS = [
  { key: "diabetes", label: "Diabetes", emoji: "💉" },
  { key: "hypertension", label: "Hypertension", emoji: "🫀" },
  { key: "heart_disease", label: "Heart Disease", emoji: "❤️" },
  { key: "obesity", label: "Obesity", emoji: "⚖️" },
  { key: "kidney_disease", label: "Kidney Disease", emoji: "🫘" },
  { key: "copd", label: "COPD", emoji: "🫁" },
  { key: "asthma", label: "Asthma", emoji: "💨" },
  { key: "liver_disease", label: "Liver Disease", emoji: "🫐" },
  { key: "thyroid_disorder", label: "Thyroid", emoji: "🦋" },
];

export default function SearchPage({ onSearch, loading, error }) {
  const [query, setQuery] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [age, setAge] = useState("");
  const [gender, setGender] = useState("");
  const [comorbidities, setComorbidities] = useState([]);
  const [budgetLakhs, setBudgetLakhs] = useState(0);

  const toggleComorbidity = (c) => {
    setComorbidities((prev) =>
      prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]
    );
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (query.trim()) {
      // Build the enriched query string with advanced params
      let enrichedQuery = query.trim();
      if (age) enrichedQuery += `, ${age} year old`;
      if (gender) enrichedQuery += ` ${gender}`;
      if (comorbidities.length) enrichedQuery += `, has ${comorbidities.join(", ").replace(/_/g, " ")}`;
      if (budgetLakhs > 0) enrichedQuery += `, under ${budgetLakhs} lakhs`;

      onSearch(enrichedQuery, {
        age: age ? parseInt(age) : null,
        gender: gender || null,
        comorbidities: comorbidities.length ? comorbidities : null,
        budget_lakhs: budgetLakhs > 0 ? budgetLakhs : null,
      });
    }
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-start px-4 py-8 sm:py-16 relative overflow-hidden">
      {/* Background decoration */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 -left-32 w-96 h-96 bg-indigo-500/10 rounded-full blur-3xl" />
        <div className="absolute top-1/3 -right-32 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 left-1/3 w-64 h-64 bg-purple-500/8 rounded-full blur-3xl" />
      </div>

      <div className="relative z-10 w-full max-w-4xl mx-auto">
        {/* Header */}
        <div className="text-center mb-12">
          <div className="flex items-center justify-center gap-3 mb-6">
            <div className="w-12 h-12 animated-gradient rounded-2xl flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <Stethoscope className="w-7 h-7 text-white" />
            </div>
            <h1 className="text-3xl font-bold text-white tracking-tight">MediGuide</h1>
          </div>
          <h2 className="text-4xl sm:text-5xl font-extrabold text-white mb-4 leading-tight">
            Find the right hospital.<br />
            <span className="gradient-text">Know the real cost.</span>
          </h2>
          <p className="text-lg text-slate-400 max-w-2xl mx-auto">
            AI-powered hospital discovery & cost estimation for India.
            Describe your condition in plain language — we'll handle the rest.
          </p>
        </div>

        {/* Search box */}
        <div className="w-full max-w-2xl mx-auto mb-4">
          <form onSubmit={handleSubmit} className="relative">
            <div className="glass-card p-1.5 flex gap-2 transition-all duration-300 focus-within:border-indigo-500/50 focus-within:shadow-lg focus-within:shadow-indigo-500/10">
              <div className="flex-1 flex items-center gap-3 px-4">
                <Search className="w-5 h-5 text-slate-400 shrink-0" />
                <input
                  id="search-input"
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="e.g. knee replacement in Pune, patient has diabetes, budget 3 lakhs..."
                  className="w-full py-3.5 text-white placeholder-slate-500 bg-transparent outline-none text-base"
                  disabled={loading}
                />
              </div>
              <button
                id="search-button"
                type="submit"
                disabled={loading || !query.trim()}
                className="animated-gradient text-white px-8 py-3.5 rounded-xl font-semibold flex items-center gap-2.5 transition-all duration-300 disabled:opacity-30 hover:shadow-lg hover:shadow-indigo-500/25 hover:scale-[1.02] active:scale-[0.98]"
              >
                {loading ? (
                  <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                ) : (
                  <Sparkles className="w-5 h-5" />
                )}
                {loading ? "🧠 Synthesizing Clinical Pathway..." : "Search"}
              </button>
            </div>
          </form>

          {error && (
            <div className="mt-4 p-4 bg-red-500/10 border border-red-500/20 rounded-xl text-red-300 text-sm flex items-start gap-2">
              <span className="text-red-400 mt-0.5">⚠</span>
              {error}
            </div>
          )}
        </div>

        {/* Advanced options toggle */}
        <div className="max-w-2xl mx-auto mb-4">
          <button
            id="advanced-toggle"
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="flex items-center gap-2 text-sm text-slate-400 hover:text-indigo-300 transition-colors mx-auto"
          >
            <Sliders className="w-4 h-4" />
            Advanced Options
            {showAdvanced ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>

        {/* Advanced options panel */}
        {showAdvanced && (
          <div className="max-w-2xl mx-auto mb-8 glass-card p-5 slide-up">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-5">
              {/* Age */}
              <div>
                <label className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5 block">
                  Patient Age
                </label>
                <div className="flex items-center gap-2">
                  <User className="w-4 h-4 text-slate-500" />
                  <input
                    id="age-input"
                    type="number"
                    min="1"
                    max="120"
                    value={age}
                    onChange={(e) => setAge(e.target.value)}
                    placeholder="e.g. 65"
                    className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-600 outline-none focus:border-indigo-500/50 transition-colors"
                  />
                </div>
              </div>

              {/* Gender */}
              <div>
                <label className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5 block">
                  Gender
                </label>
                <select
                  id="gender-select"
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500/50 transition-colors appearance-none cursor-pointer"
                  style={{ backgroundImage: "none" }}
                >
                  <option value="" className="bg-slate-800">Not specified</option>
                  <option value="male" className="bg-slate-800">Male</option>
                  <option value="female" className="bg-slate-800">Female</option>
                </select>
              </div>

              {/* Budget */}
              <div>
                <label className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-1.5 block">
                  Budget {budgetLakhs > 0 ? `— ₹${budgetLakhs}L` : ""}
                </label>
                <input
                  id="budget-slider"
                  type="range"
                  min="0"
                  max="20"
                  step="0.5"
                  value={budgetLakhs}
                  onChange={(e) => setBudgetLakhs(parseFloat(e.target.value))}
                  className="w-full accent-indigo-500 cursor-pointer mt-1"
                />
                <div className="flex justify-between text-[10px] text-slate-600 mt-0.5">
                  <span>No limit</span>
                  <span>₹20L</span>
                </div>
              </div>
            </div>

            {/* Comorbidities */}
            <div>
              <label className="text-xs font-medium text-slate-400 uppercase tracking-wider mb-2 block">
                Known Conditions
              </label>
              <div className="flex flex-wrap gap-2">
                {COMORBIDITY_OPTIONS.map((c) => {
                  const isActive = comorbidities.includes(c.key);
                  return (
                    <button
                      key={c.key}
                      id={`comorbidity-${c.key}`}
                      type="button"
                      onClick={() => toggleComorbidity(c.key)}
                      className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all duration-200 flex items-center gap-1.5 ${
                        isActive
                          ? "bg-indigo-500/30 text-indigo-200 border border-indigo-500/40 shadow-sm shadow-indigo-500/10"
                          : "bg-white/5 text-slate-400 border border-white/10 hover:bg-white/8 hover:text-slate-300"
                      }`}
                    >
                      <span>{c.emoji}</span>
                      {c.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* Example queries */}
        <div className="max-w-2xl mx-auto mb-16">
          <p className="text-sm text-slate-500 mb-3 text-center font-medium tracking-wide uppercase">
            Try an example query
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {EXAMPLE_QUERIES.map((q, i) => (
              <button
                key={i}
                id={`example-query-${i}`}
                onClick={() => { setQuery(q.text); onSearch(q.text, {}); }}
                disabled={loading}
                className="text-left text-sm text-slate-300 glass-card px-4 py-3 transition-all duration-200 hover:bg-white/10 hover:border-indigo-500/30 hover:text-white group disabled:opacity-50"
              >
                <span className="mr-2">{q.icon}</span>
                <span className="group-hover:text-white transition-colors">{q.text}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Features grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-12">
          {FEATURES.map(({ icon: Icon, title, desc, gradient }) => (
            <div key={title} className="glass-card p-5 group hover:bg-white/8 transition-all duration-300">
              <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${gradient} flex items-center justify-center mb-4 group-hover:scale-110 transition-transform duration-300 shadow-lg`}>
                <Icon className="w-5 h-5 text-white" />
              </div>
              <h3 className="font-semibold text-white text-sm mb-1.5">{title}</h3>
              <p className="text-slate-400 text-xs leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>

        {/* Disclaimer */}
        <div className="text-center">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-300/80 text-xs">
            <Shield className="w-3.5 h-3.5" />
            Decision support only — not medical advice. Always consult a qualified doctor.
          </div>
        </div>
      </div>
    </div>
  );
}
