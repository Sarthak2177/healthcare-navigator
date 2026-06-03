import React from "react";
import { Phone, AlertTriangle, MapPin, Navigation } from "lucide-react";

export default function EmergencyBanner({ hospitals, city }) {
  // Sort hospitals by distance if available, otherwise take first
  const sorted = [...(hospitals || [])].sort((a, b) => (a.distance_km || 999) - (b.distance_km || 999));
  const nearest = sorted[0];

  if (!nearest) return null;

  return (
    <div className="mb-6 rounded-2xl overflow-hidden slide-up border-2 border-red-500/50 shadow-[0_0_30px_rgba(239,68,68,0.2)]">
      {/* Red gradient header */}
      <div className="bg-gradient-to-r from-red-600 to-red-500 px-6 py-4 flex items-center gap-3">
        <div className="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center animate-pulse">
          <AlertTriangle className="w-5 h-5 text-white" />
        </div>
        <div>
          <div className="text-white font-bold text-lg">🚨 Emergency Mode Activated</div>
          <div className="text-red-100 text-sm">Showing nearest hospitals sorted by distance. Cost calculations are secondary in emergencies.</div>
        </div>
      </div>

      {/* Nearest hospital card */}
      <div className="bg-red-950/30 backdrop-blur-sm p-5">
        <div className="text-xs text-red-300 font-semibold uppercase tracking-wider mb-2">Nearest Hospital</div>
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <div className="text-white font-bold text-xl">{nearest.name}</div>
            {nearest.address && (
              <div className="text-sm text-red-200/70 flex items-center gap-1 mt-1">
                <MapPin className="w-3.5 h-3.5" /> {nearest.address}
              </div>
            )}
            {nearest.distance_km && (
              <div className="text-sm text-red-200/70 flex items-center gap-1 mt-1">
                <Navigation className="w-3.5 h-3.5" /> {nearest.distance_km} km away
              </div>
            )}
          </div>
          <div className="flex gap-2">
            <a
              href={`tel:108`}
              className="flex items-center gap-2 bg-white text-red-600 font-bold px-5 py-3 rounded-xl hover:bg-red-50 transition-colors shadow-lg text-sm"
            >
              <Phone className="w-4 h-4" /> Call Ambulance (108)
            </a>
            {nearest.lat && nearest.lng && (
              <a
                href={`https://www.google.com/maps/dir/?api=1&destination=${nearest.lat},${nearest.lng}`}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 bg-red-500/20 text-white font-bold px-5 py-3 rounded-xl hover:bg-red-500/30 transition-colors border border-red-500/30 text-sm"
              >
                <Navigation className="w-4 h-4" /> Get Directions
              </a>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
