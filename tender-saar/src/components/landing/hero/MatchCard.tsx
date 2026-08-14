"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import {
  ArrowUpRight,
  Building2,
  CalendarDays,
  IndianRupee,
  MapPin,
  Sparkles,
} from "lucide-react";

interface MatchCardProps {
  department: string;
  title: string;
  amount: string;
  match: number;
  location: string;
}

export default function MatchCard({
  department,
  title,
  amount,
  match,
  location,
}: MatchCardProps) {
  return (
    <motion.div
      whileHover={{
        y: -6,
        scale: 1.015,
      }}
      transition={{
        duration: 0.25,
      }}
      className="group relative overflow-hidden rounded-3xl border border-white/10 bg-[#101C2C]/90 p-6 backdrop-blur-xl"
    >
      {/* Glow */}

      <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-[#D9A94E]/10 blur-3xl transition-all duration-500 group-hover:bg-[#D9A94E]/20" />

      {/* Header */}

      <div className="relative flex items-start justify-between">

        <div className="flex gap-4">

          <div className="rounded-2xl bg-[#D9A94E]/10 p-3">

            <Building2
              size={22}
              className="text-[#D9A94E]"
            />

          </div>

          <div>

            <p className="font-mono text-xs uppercase tracking-[2px] text-slate-500">

              {department}

            </p>

            <h3 className="mt-1 text-lg font-semibold leading-6 text-white">

              {title}

            </h3>

          </div>

        </div>

        <div className="rounded-full bg-[#D9A94E] px-4 py-2 text-xs font-bold text-[#0A1522]">

          {match}% Match

        </div>

      </div>

      {/* Info */}

      <div className="relative mt-8 grid grid-cols-3 gap-4">

        <div>

          <p className="mb-2 text-xs text-slate-500">
            Value
          </p>

          <div className="flex items-center gap-1 font-semibold text-white">

            <IndianRupee
              size={15}
              className="text-[#D9A94E]"
            />

            {amount.replace("₹", "")}

          </div>

        </div>

        <div>

          <p className="mb-2 text-xs text-slate-500">
            Location
          </p>

          <div className="flex items-center gap-1 text-white">

            <MapPin
              size={15}
              className="text-[#35B8A6]"
            />

            {location}

          </div>

        </div>

        <div>

          <p className="mb-2 text-xs text-slate-500">
            Closing
          </p>

          <div className="flex items-center gap-1 text-white">

            <CalendarDays
              size={15}
              className="text-[#FF7A5C]"
            />

            3 Days

          </div>

        </div>

      </div>

      {/* Footer */}

      <div className="relative mt-8 flex items-center justify-between">

        <div className="flex items-center gap-2 text-sm text-[#D9A94E]">

          <Sparkles size={16} />

          AI Recommended

        </div>

        <Link href="/search" className="flex items-center gap-2 rounded-xl bg-[#D9A94E] px-5 py-2 font-semibold text-[#0A1522] transition hover:bg-[#E5BC6B]">

          View

          <ArrowUpRight size={16} />

        </Link>

      </div>
    </motion.div>
  );
}
