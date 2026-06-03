import React from "react";
import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Fix default marker icon issue in React
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png",
  iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png",
  shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png",
});

const TIER_COLORS = {
  premium: "#a855f7",
  mid: "#3b82f6",
  budget: "#10b981",
};

function createTierIcon(tier) {
  const color = TIER_COLORS[tier] || "#6366f1";
  return L.divIcon({
    className: "custom-marker",
    html: `<div style="
      width: 32px; height: 32px; border-radius: 50% 50% 50% 0;
      background: ${color}; transform: rotate(-45deg);
      display: flex; align-items: center; justify-content: center;
      box-shadow: 0 4px 12px ${color}66; border: 2px solid white;
    "><div style="transform: rotate(45deg); color: white; font-size: 14px;">🏥</div></div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32],
  });
}

export default function HospitalMap({ hospitals, city }) {
  const validHospitals = hospitals?.filter((h) => h.lat && h.lng) || [];

  if (validHospitals.length === 0) {
    return (
      <div className="glass-card p-8 text-center text-slate-400 slide-up">
        <p className="text-lg mb-2">📍 No Map Coordinates Available</p>
        <p className="text-sm">Hospital location data (lat/lng) is not available for this query. Try searching a city with scraped Google Maps data.</p>
      </div>
    );
  }

  const center = [
    validHospitals.reduce((s, h) => s + h.lat, 0) / validHospitals.length,
    validHospitals.reduce((s, h) => s + h.lng, 0) / validHospitals.length,
  ];

  return (
    <div className="slide-up">
      <h3 className="text-lg font-bold text-white mb-3 flex items-center gap-2">
        📍 Hospital Locations in {city}
      </h3>
      <p className="text-sm text-slate-400 mb-4">
        <span className="inline-block w-3 h-3 rounded-full bg-purple-500 mr-1"></span> Premium
        <span className="inline-block w-3 h-3 rounded-full bg-blue-500 ml-3 mr-1"></span> Mid-tier
        <span className="inline-block w-3 h-3 rounded-full bg-emerald-500 ml-3 mr-1"></span> Budget
      </p>
      <div className="rounded-2xl overflow-hidden border border-white/10 shadow-xl" style={{ height: "480px" }}>
        <MapContainer center={center} zoom={12} style={{ height: "100%", width: "100%" }} scrollWheelZoom={true}>
          <TileLayer
            attribution='&copy; <a href="https://carto.com/">CARTO</a>'
            url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
          />
          {validHospitals.map((h) => (
            <Marker key={h.id} position={[h.lat, h.lng]} icon={createTierIcon(h.tier)}>
              <Popup>
                <div style={{ minWidth: 200, fontFamily: "Inter, sans-serif" }}>
                  <strong style={{ fontSize: 14 }}>{h.name}</strong>
                  <div style={{ fontSize: 12, color: "#888", marginTop: 4 }}>
                    ⭐ {h.rating} ({h.review_count} reviews){h.beds > 0 ? ` · ${h.beds} beds` : ''}
                  </div>
                  {h.address && <div style={{ fontSize: 11, color: "#aaa", marginTop: 4 }}>📍 {h.address}</div>}
                  {h.phone && <div style={{ fontSize: 11, color: "#aaa", marginTop: 2 }}>📞 {h.phone}</div>}
                  <div style={{ marginTop: 6 }}>
                    <span style={{
                      padding: "2px 8px", borderRadius: 12, fontSize: 10, fontWeight: 600,
                      background: TIER_COLORS[h.tier] || "#6366f1", color: "white"
                    }}>
                      {(h.tier || "mid").toUpperCase()}
                    </span>
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
}
