"use client";

import { motion } from "framer-motion";
import {
  Building2,
  ScanSearch,
  BrainCircuit,
  BellRing,
  ArrowDown,
} from "lucide-react";

const steps = [
  {
    icon: Building2,
    ref: "TS/01",
    title: "Business Profile",
    desc: "Complete your company profile once.",
  },
  {
    icon: ScanSearch,
    ref: "TS/02",
    title: "Portal Scanning",
    desc: "Tender Saar scans all supported portals 24×7.",
  },
  {
    icon: BrainCircuit,
    ref: "TS/03",
    title: "AI Matching",
    desc: "AI finds tenders matching your business.",
  },
  {
    icon: BellRing,
    ref: "TS/04",
    title: "Instant Alerts",
    desc: "Email & WhatsApp notifications.",
  },
];

export default function HowItWorks() {
  return (
    <section id="how-it-works" className="relative bg-transparent py-32">
      <div className="mx-auto max-w-7xl px-6">

        <div className="mb-20 text-center">

          <p className="mb-4 font-mono text-xs uppercase tracking-[3px] text-[#D9A94E]">
            Process File TS/2026
          </p>

          <h2 className="font-heading text-5xl font-bold text-white">
            How Tender Saar Works
          </h2>

          <p className="mt-5 text-slate-400">
            AI continuously monitors every opportunity for your business.
          </p>

        </div>

        <div className="grid gap-10 md:grid-cols-4">

          {steps.map((step, index) => {

            const Icon = step.icon;

            return (

              <motion.div
                key={step.title}
                whileHover={{ y: -8 }}
                className="relative rounded-3xl border border-white/10 bg-[#101E30] p-8"
              >

                <div className="mb-6 flex items-center justify-between">

                  <div className="inline-flex rounded-xl bg-[#D9A94E]/10 p-4">

                    <Icon
                      size={30}
                      className="text-[#D9A94E]"
                    />

                  </div>

                  <span className="font-mono text-xs text-slate-500">
                    {step.ref}
                  </span>

                </div>

                <h3 className="font-heading text-2xl font-semibold text-white">
                  {step.title}
                </h3>

                <p className="mt-4 text-slate-400">
                  {step.desc}
                </p>

                {index !== 3 && (
                  <ArrowDown
                    className="absolute -bottom-8 left-1/2 hidden -translate-x-1/2 text-[#D9A94E] md:block"
                    size={28}
                  />
                )}

              </motion.div>

            );

          })}

        </div>

      </div>
    </section>
  );
}
