"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import {
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Play,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import { heroData } from "@/data/hero";

export default function HeroContent() {
  return (
    <motion.div
      initial={{
        opacity: 0,
        x: -40,
      }}
      animate={{
        opacity: 1,
        x: 0,
      }}
      transition={{
        duration: 0.8,
      }}
      className="flex-1 max-w-2xl"
    >
      {/* Badge */}

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="inline-flex items-center gap-2 rounded-full border border-[#D9A94E]/30 bg-[#D9A94E]/10 px-5 py-2"
      >
        <Sparkles
          size={16}
          className="text-[#D9A94E]"
        />

        <span className="text-sm font-semibold text-[#E5BC6B]">
          {heroData.badge}
        </span>
      </motion.div>

      {/* Heading */}

      <h1 className="mt-8 font-heading text-5xl font-black leading-[1.08] text-white md:text-6xl">

        {heroData.title.line1}

        <br />

        <span className="bg-gradient-to-r from-[#D9A94E] via-[#E5BC6B] to-[#35B8A6] bg-clip-text text-transparent">

          {heroData.title.highlight}

        </span>

        <br />

        {heroData.title.line2}

      </h1>

      {/* Description */}

      <p className="mt-8 max-w-2xl text-lg leading-8 text-slate-300">

        {heroData.description}

      </p>

      {/* Buttons */}

      <div className="mt-10 flex flex-wrap gap-4">

        <Link href="/start" className="group flex items-center gap-2 rounded-2xl bg-[#D9A94E] px-8 py-4 text-lg font-bold text-[#0A1522] transition hover:bg-[#E5BC6B]">

          {heroData.buttons.primary}

          <ArrowRight
            size={20}
            className="transition group-hover:translate-x-1"
          />

        </Link>

        <Link href="/portals" className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/5 px-8 py-4 text-lg font-semibold text-white backdrop-blur hover:bg-white/10">

          <Play size={18} />

          {heroData.buttons.secondary}

        </Link>

      </div>

      {/* Trust */}

      <div className="mt-14">

        <p className="mb-5 font-mono text-sm uppercase tracking-[3px] text-slate-500">

          Trusted Procurement Sources

        </p>

        <div className="flex flex-wrap gap-4">

          {heroData.trust.map((item) => (

            <div
              key={item}
              className="rounded-xl border border-white/10 bg-[#16283F]/80 px-5 py-3 text-sm font-semibold text-slate-200 backdrop-blur"
            >
              {item}
            </div>

          ))}

        </div>

      </div>

      {/* Highlights */}

      <div className="mt-16 grid gap-6 sm:grid-cols-3">

        <div className="rounded-2xl border border-white/10 bg-[#16283F]/80 p-5 backdrop-blur">

          <BrainCircuit
            className="mb-4 text-[#D9A94E]"
            size={28}
          />

          <h3 className="font-bold text-white">
            AI Matching
          </h3>

          <p className="mt-2 text-sm leading-6 text-slate-400">
            Every tender matched with your company profile.
          </p>

        </div>

        <div className="rounded-2xl border border-white/10 bg-[#16283F]/80 p-5 backdrop-blur">

          <Zap
            className="mb-4 text-[#35B8A6]"
            size={28}
          />

          <h3 className="font-bold text-white">
            Instant Alerts
          </h3>

          <p className="mt-2 text-sm leading-6 text-slate-400">
            Email & WhatsApp alerts in real time.
          </p>

        </div>

        <div className="rounded-2xl border border-white/10 bg-[#16283F]/80 p-5 backdrop-blur">

          <ShieldCheck
            className="mb-4 text-[#FF7A5C]"
            size={28}
          />

          <h3 className="font-bold text-white">
            Verified Data
          </h3>

          <p className="mt-2 text-sm leading-6 text-slate-400">
            Government sources only. No duplicate tenders.
          </p>

        </div>

      </div>

      {/* Bottom Points */}

      <div className="mt-12 flex flex-wrap gap-6">

        {[
          "24×7 AI Monitoring",
          "Government Verified",
          "Zero Spam",
        ].map((item) => (

          <div
            key={item}
            className="flex items-center gap-2"
          >

            <CheckCircle2
              size={18}
              className="text-[#35B8A6]"
            />

            <span className="text-slate-300">

              {item}

            </span>

          </div>

        ))}

      </div>

    </motion.div>
  );
}
