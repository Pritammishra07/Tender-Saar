"use client";

import { motion } from "framer-motion";
import {
  BellRing,
  FileText,
  FileCheck2,
  CheckCircle2,
} from "lucide-react";

interface NotificationCardProps {
  type?: "match" | "new" | "document";
  title: string;
  subtitle: string;
  time?: string;
}

const styles = {
  match: { Icon: BellRing, color: "#D9A94E", label: "MATCH" },
  new: { Icon: FileText, color: "#35B8A6", label: "NEW" },
  document: { Icon: FileCheck2, color: "#FF7A5C", label: "READY" },
};

export default function NotificationCard({
  type = "match",
  title,
  subtitle,
  time,
}: NotificationCardProps) {
  const { Icon, color, label } = styles[type];

  return (
    <motion.div
      animate={{
        y: [-6, 6, -6],
      }}
      transition={{
        duration: 4,
        repeat: Infinity,
        ease: "easeInOut",
      }}
      whileHover={{
        scale: 1.04,
      }}
      className="relative w-[270px] overflow-hidden rounded-3xl border border-white/10 bg-[#101C2C]/95 p-5 shadow-[0_20px_60px_rgba(0,0,0,.45)] backdrop-blur-xl"
    >
      {/* Glow */}

      <div
        className="absolute -right-8 -top-8 h-36 w-36 rounded-full blur-3xl"
        style={{ backgroundColor: `${color}22` }}
      />

      <div className="relative flex gap-4">

        <div
          className="rounded-2xl p-3"
          style={{ backgroundColor: `${color}1A` }}
        >

          <Icon
            style={{ color }}
            size={20}
          />

        </div>

        <div className="flex-1">

          <div className="flex items-center justify-between">

            <h3 className="text-sm font-semibold text-white">

              {title}

            </h3>

          </div>

          <p className="mt-1.5 text-xs leading-5 text-slate-400">

            {subtitle}

          </p>

          <div className="mt-4 flex items-center justify-between">

            <div
              className="flex items-center gap-1.5 rounded-full px-3 py-1"
              style={{ backgroundColor: `${color}1A` }}
            >

              <CheckCircle2
                size={12}
                style={{ color }}
              />

              <span
                className="font-mono text-[10px] font-semibold"
                style={{ color }}
              >

                {label}

              </span>

            </div>

            <span className="text-[10px] text-slate-500">

              {time ?? "Just now"}

            </span>

          </div>

        </div>

      </div>
    </motion.div>
  );
}
