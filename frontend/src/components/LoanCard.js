import React, { useState } from "react";
import { Heart, TrendingUp, IndianRupee, Check, Info, Shield } from "lucide-react";

export default function LoanCard({ loan }) {
  const [selected, setSelected] = useState(2); // default 36 months

  if (!loan) return null;

  return (
    <div className="space-y-4 slide-up">
      {/* Main loan card */}
      <div className="glass-card p-6">
        <div className="flex items-center gap-2 mb-6">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-pink-500 to-rose-500 flex items-center justify-center">
            <Heart className="w-4 h-4 text-white" />
          </div>
          <div>
            <h3 className="text-white font-semibold text-lg">Healthcare Loan Options</h3>
            <p className="text-slate-400 text-xs">Pre-qualified EMI plans for your estimated treatment cost</p>
          </div>
        </div>

        {/* Recommended loan amount */}
        <div className="bg-gradient-to-r from-pink-500/10 to-rose-500/10 border border-pink-500/20 rounded-2xl p-5 mb-6">
          <div className="text-sm text-slate-400 mb-1">Recommended Loan Amount</div>
          <div className="text-3xl font-extrabold text-white">
            ₹{loan.recommended_loan_lakhs?.toFixed(2)} <span className="text-lg text-slate-400">Lakhs</span>
          </div>
          <div className="flex items-center gap-3 mt-2 text-xs text-slate-500">
            <span>Interest Rate: <span className="text-pink-300 font-medium">{loan.interest_rate_percent}% p.a.</span></span>
            <span>•</span>
            <span>₹{loan.recommended_loan_inr?.toLocaleString()} INR</span>
          </div>
        </div>

        {/* EMI Options */}
        <h4 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-1.5">
          <TrendingUp className="w-4 h-4 text-pink-400" />
          Choose Your Tenure
        </h4>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
          {loan.emi_options?.map((opt, i) => {
            const isSelected = i === selected;
            return (
              <button
                key={i}
                id={`emi-option-${opt.tenure_months}`}
                onClick={() => setSelected(i)}
                className={`relative p-4 rounded-xl text-left transition-all duration-300 ${
                  isSelected
                    ? "bg-gradient-to-br from-pink-500/20 to-rose-500/20 border border-pink-500/40 shadow-lg shadow-pink-500/10"
                    : "glass-card hover:bg-white/6"
                }`}
              >
                {isSelected && (
                  <div className="absolute -top-2 -right-2 w-5 h-5 bg-pink-500 rounded-full flex items-center justify-center">
                    <Check className="w-3 h-3 text-white" />
                  </div>
                )}
                <div className="text-xs text-slate-400 mb-1">{opt.tenure_label}</div>
                <div className="text-xl font-bold text-white flex items-center">
                  <IndianRupee className="w-4 h-4 text-slate-400" />
                  {opt.emi_per_month?.toLocaleString()}
                </div>
                <div className="text-[10px] text-slate-500 mt-0.5">per month</div>
              </button>
            );
          })}
        </div>

        {/* Selected plan details */}
        {loan.emi_options?.[selected] && (
          <div className="glass-card p-4">
            <div className="flex items-center gap-2 mb-3">
              <IndianRupee className="w-4 h-4 text-pink-400" />
              <h5 className="text-sm font-semibold text-white">Plan Summary — {loan.emi_options[selected].tenure_label}</h5>
            </div>
            <div className="grid grid-cols-3 gap-4">
              <div>
                <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-0.5">Monthly EMI</div>
                <div className="text-lg font-bold text-white">₹{loan.emi_options[selected].emi_per_month?.toLocaleString()}</div>
              </div>
              <div>
                <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-0.5">Total Payable</div>
                <div className="text-lg font-bold text-slate-300">₹{(loan.emi_options[selected].total_payable / 100000)?.toFixed(2)}L</div>
              </div>
              <div>
                <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-0.5">Total Interest</div>
                <div className="text-lg font-bold text-amber-400">₹{loan.emi_options[selected].total_interest?.toLocaleString()}</div>
              </div>
            </div>

            {/* Visual breakdown */}
            <div className="mt-4">
              <div className="flex items-center gap-1 mb-1">
                <span className="text-[10px] text-slate-500">Principal vs Interest</span>
              </div>
              <div className="h-3 bg-white/5 rounded-full overflow-hidden flex">
                <div
                  className="h-full bg-gradient-to-r from-pink-500 to-rose-500 rounded-l-full"
                  style={{ width: `${(loan.recommended_loan_inr / loan.emi_options[selected].total_payable) * 100}%` }}
                />
                <div
                  className="h-full bg-amber-500/50 rounded-r-full"
                  style={{ width: `${(loan.emi_options[selected].total_interest / loan.emi_options[selected].total_payable) * 100}%` }}
                />
              </div>
              <div className="flex justify-between text-[10px] text-slate-500 mt-1">
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-pink-500"></span> Principal</span>
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-amber-500/50"></span> Interest</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Info note */}
      <div className="flex items-start gap-2 text-xs text-slate-500 px-2">
        <Info className="w-3.5 h-3.5 text-cyan-500/50 mt-0.5 shrink-0" />
        <span>{loan.note}</span>
      </div>

      {/* Disclaimer */}
      <div className="flex items-start gap-2 text-xs text-slate-500 px-2">
        <Shield className="w-3.5 h-3.5 text-amber-500/50 mt-0.5 shrink-0" />
        <span>Loan estimates are indicative. Actual rates, eligibility, and terms depend on your credit profile and the chosen NBFC/bank.</span>
      </div>
    </div>
  );
}
