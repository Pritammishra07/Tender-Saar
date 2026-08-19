"use client";

import {
  Sparkles,
  FileText,
  AlarmClock,
  BellRing,
} from "lucide-react";
import { tickerItems, type TickerItem } from "@/data/ticker";

const iconFor = (type: TickerItem["type"]) => {
  switch (type) {
    case "match":
      return { Icon: Sparkles, color: "#D9A94E" };
    case "new":
      return { Icon: FileText, color: "#35B8A6" };
    case "deadline":
      return { Icon: AlarmClock, color: "#FF7A5C" };
    default:
      return { Icon: BellRing, color: "#35B8A6" };
  }
};

function TickerRow() {
  return (
    <div className="flex shrink-0 items-center">
      {tickerItems.map((item) => {
        const { Icon, color } = iconFor(item.type);
        return (
          <div
            key={item.id}
            className="flex items-center gap-2 px-6 text-sm text-slate-300"
          >
            <Icon size={14} style={{ color }} />
            <span>{item.text}</span>
            <span className="ml-6 text-white/10">/</span>
          </div>
        );
      })}
    </div>
  );
}

export default function LiveTicker() {
  return (
    <div className="relative z-40 overflow-hidden border-y border-white/5 bg-[#0A1522]/80 py-2.5 backdrop-blur">
      <div className="flex w-max animate-[ticker_38s_linear_infinite] hover:[animation-play-state:paused]">
        <TickerRow />
        <TickerRow />
      </div>

      <style>{`
        @keyframes ticker {
          from { transform: translateX(0); }
          to { transform: translateX(-50%); }
        }
      `}</style>
    </div>
  );
}
