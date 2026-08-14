"use client";

import { motion } from "framer-motion";
import {
  FileText,
  Brain,
  Bell,
  Trophy,
} from "lucide-react";

const stats = [
  {
    icon: FileText,
    value: "4,281+",
    label: "Tenders Today",
    color: "#D9A94E",
  },
  {
    icon: Brain,
    value: "612",
    label: "AI Matches",
    color: "#35B8A6",
  },
  {
    icon: Bell,
    value: "324",
    label: "Alerts Sent",
    color: "#FF7A5C",
  },
  {
    icon: Trophy,
    value: "94%",
    label: "Win Accuracy",
    color: "#D9A94E",
  },
];

export default function Stats() {
  return (
    <section className="relative bg-transparent py-32">

      <div className="mx-auto max-w-7xl px-6">

        <div className="mb-16 text-center">

          <p className="mb-4 font-mono text-xs uppercase tracking-[3px] text-[#35B8A6]">
            TS / Registry — Live
          </p>

          <h2 className="font-heading text-5xl font-bold text-white">
            Live Platform Statistics
          </h2>

          <p className="mt-5 text-slate-400">
            Real-time AI activity across government tender portals.
          </p>

        </div>

        <div className="grid gap-8 md:grid-cols-2 xl:grid-cols-4">

          {stats.map((item) => {

            const Icon = item.icon;

            return (

              <motion.div
                key={item.label}
                whileHover={{
                  y: -8,
                  scale: 1.03,
                }}
                className="rounded-3xl border border-white/10 bg-gradient-to-br from-[#16283F] to-[#0E1C2F] p-8"
              >

                <div
                  className="mb-6 inline-flex rounded-xl p-4"
                  style={{ backgroundColor: `${item.color}1F` }}
                >

                  <Icon
                    style={{ color: item.color }}
                    size={28}
                  />

                </div>

                <h3 className="font-heading text-5xl font-bold text-white">

                  {item.value}

                </h3>

                <p className="mt-3 text-slate-400">

                  {item.label}

                </p>

              </motion.div>

            );

          })}

        </div>

      </div>

    </section>
  );
}
