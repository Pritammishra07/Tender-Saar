"use client";

import { motion } from "framer-motion";
import {
  Activity,
  BrainCircuit,
  BellRing,
  Database,
  CheckCircle2,
} from "lucide-react";

const activity = [
  {
    icon: Database,
    title: "Scanning Government Portals",
    value: "18 Portals Online",
    status: "LIVE",
    color: "#35B8A6",
  },
  {
    icon: BrainCircuit,
    title: "AI Matching Engine",
    value: "612 Tenders Analysed",
    status: "RUNNING",
    color: "#D9A94E",
  },
  {
    icon: BellRing,
    title: "Notifications",
    value: "324 Alerts Sent",
    status: "ACTIVE",
    color: "#FF7A5C",
  },
  {
    icon: CheckCircle2,
    title: "Duplicate Removal",
    value: "97.8% Accuracy",
    status: "DONE",
    color: "#35B8A6",
  },
];

export default function LiveActivity() {
  return (
    <section className="relative bg-transparent py-32">

      <div className="mx-auto max-w-7xl px-6">

        <div className="mb-16 text-center">

          <div className="inline-flex items-center gap-2 rounded-full border border-[#35B8A6]/30 bg-[#35B8A6]/10 px-5 py-2 text-sm text-[#35B8A6]">

            <Activity size={16} />

            LIVE AI ENGINE

          </div>

          <h2 className="mt-6 font-heading text-5xl font-bold text-white">

            Monitoring Government Portals 24×7

          </h2>

          <p className="mt-5 text-lg text-slate-400">

            Every minute our AI scans new tenders, removes duplicates,
            analyses eligibility and alerts your business instantly.

          </p>

        </div>

        <div className="grid gap-8 lg:grid-cols-2">

          <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-[#16283F] to-[#0E1C2F] p-8">

            <h3 className="mb-8 font-heading text-2xl font-bold text-white">

              AI Activity Feed

            </h3>

            <div className="space-y-6">

              {activity.map((item) => {

                const Icon = item.icon;

                return (

                  <motion.div
                    key={item.title}
                    whileHover={{ x: 8 }}
                    className="flex items-center justify-between rounded-2xl bg-[#101E30] p-5"
                  >

                    <div className="flex items-center gap-4">

                      <div
                        className="rounded-xl p-3"
                        style={{ backgroundColor: `${item.color}1F` }}
                      >

                        <Icon
                          style={{ color: item.color }}
                          size={22}
                        />

                      </div>

                      <div>

                        <h4 className="font-semibold text-white">

                          {item.title}

                        </h4>

                        <p className="text-sm text-slate-400">

                          {item.value}

                        </p>

                      </div>

                    </div>

                    <span
                      className="rounded-full px-3 py-1 font-mono text-xs font-bold text-[#0A1522]"
                      style={{ backgroundColor: item.color }}
                    >

                      {item.status}

                    </span>

                  </motion.div>

                );

              })}

            </div>

          </div>

          <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-[#16283F] to-[#0E1C2F] p-8">

            <h3 className="mb-8 font-heading text-2xl font-bold text-white">

              Live Scan Timeline

            </h3>

            <div className="space-y-6">

              {[
                "Scanning GeM Portal...",
                "CPWD updated 14 tenders",
                "AI matched Electrical Contractor",
                "Email notification delivered",
                "Waiting for next scan...",
              ].map((item, index) => (

                <motion.div
                  key={index}
                  initial={{ opacity: 0 }}
                  whileInView={{ opacity: 1 }}
                  transition={{ delay: index * 0.15 }}
                  className="flex items-center gap-4"
                >

                  <div className="h-3 w-3 rounded-full bg-[#D9A94E]" />

                  <p className="text-slate-300">

                    {item}

                  </p>

                </motion.div>

              ))}

            </div>

          </div>

        </div>

      </div>

    </section>
  );
}
