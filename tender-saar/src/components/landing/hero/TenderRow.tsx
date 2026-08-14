"use client";

import { motion } from "framer-motion";

interface TenderRowProps {
  department: string;
  title: string;
  amount: string;
  match: number;
}

export default function TenderRow({
  department,
  title,
  amount,
  match,
}: TenderRowProps) {
  return (
    <motion.div
      whileHover={{ x: 4 }}
      className="flex items-center justify-between rounded-xl border border-white/5 bg-[#101E30] px-4 py-3"
    >
      <div className="min-w-0">
        <p className="truncate text-sm font-semibold text-white">
          {title}
        </p>
        <p className="mt-0.5 font-mono text-[11px] uppercase tracking-wide text-slate-500">
          {department}
        </p>
      </div>

      <div className="flex shrink-0 items-center gap-3 pl-4">
        <span className="text-sm font-semibold text-slate-200">
          {amount}
        </span>
        <span className="rounded-full bg-[#D9A94E]/15 px-2.5 py-1 font-mono text-[11px] font-bold text-[#D9A94E]">
          {match}%
        </span>
      </div>
    </motion.div>
  );
}
