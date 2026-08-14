"use client";

import { motion } from "framer-motion";
import {
  BrainCircuit,
  BellRing,
  FileSearch,
  ShieldCheck,
  TrendingUp,
  FileCheck,
} from "lucide-react";

const features = [
  {
    icon: BrainCircuit,
    title: "AI Tender Matching",
    desc: "Every tender is matched against your business profile.",
    color: "#D9A94E",
  },
  {
    icon: FileSearch,
    title: "Smart Search",
    desc: "Search tenders using natural language and filters.",
    color: "#35B8A6",
  },
  {
    icon: BellRing,
    title: "Instant Alerts",
    desc: "Email & WhatsApp notifications the moment a tender appears.",
    color: "#FF7A5C",
  },
  {
    icon: ShieldCheck,
    title: "Duplicate Removal",
    desc: "Only unique and relevant tenders reach your dashboard.",
    color: "#35B8A6",
  },
  {
    icon: TrendingUp,
    title: "Winning Insights",
    desc: "AI explains why a tender suits your business.",
    color: "#D9A94E",
  },
  {
    icon: FileCheck,
    title: "Document Readiness",
    desc: "Know exactly what documents you'll need before bidding.",
    color: "#FF7A5C",
  },
];

export default function Features() {
  return (
    <section id="features" className="bg-[#0A1522] py-20">

      <div className="mx-auto max-w-7xl px-6">

        <div className="mb-20 text-center">

          <p className="mb-4 font-mono text-xs uppercase tracking-[3px] text-[#D9A94E]">
            Schedule of Features
          </p>

          <h2 className="font-heading text-5xl font-bold text-white">

            Why Businesses Choose Tender Saar

          </h2>

          <p className="mt-5 text-slate-400">

            Everything required to discover, analyse and win government tenders.

          </p>

        </div>

        <div className="grid gap-8 md:grid-cols-2 xl:grid-cols-3">

          {features.map((item) => {

            const Icon = item.icon;

            return (

              <motion.div
                key={item.title}
                whileHover={{
                  y: -8,
                  scale: 1.02,
                }}
                className="rounded-3xl border border-white/10 bg-gradient-to-br from-[#16283F] to-[#0F1C2E] p-8"
              >

                <div
                  className="mb-6 inline-flex rounded-xl p-4"
                  style={{ backgroundColor: `${item.color}1F` }}
                >

                  <Icon
                    style={{ color: item.color }}
                    size={30}
                  />

                </div>

                <h3 className="font-heading text-2xl font-semibold text-white">

                  {item.title}

                </h3>

                <p className="mt-4 leading-7 text-slate-400">

                  {item.desc}

                </p>

              </motion.div>

            );

          })}

        </div>

      </div>

    </section>
  );
}
