"use client";

import { motion } from "framer-motion";
import Link from "next/link";

const plans = [
  {
    name: "Starter",
    price: "Free",
    desc: "Perfect for exploring Tender Saar.",
    features: [
      "Limited Tender Search",
      "Basic Dashboard",
      "Email Alerts",
    ],
  },
  {
    name: "Professional",
    price: "₹999/mo",
    popular: true,
    desc: "Best for MSMEs & Contractors.",
    features: [
      "Unlimited Tender Discovery",
      "AI Matching",
      "Email + WhatsApp Alerts",
      "Tender Dashboard",
      "Priority Support",
    ],
  },
  {
    name: "Enterprise",
    price: "Custom",
    desc: "For large organizations.",
    features: [
      "Unlimited Users",
      "Dedicated Manager",
      "API Integration",
      "Custom AI Models",
    ],
  },
];

export default function Pricing() {
  return (
    <section id="pricing" className="bg-[#0A1522] py-20">
      <div className="mx-auto max-w-7xl px-6">

        <div className="mb-16 text-center">
          <p className="mb-4 font-mono text-xs uppercase tracking-[3px] text-[#35B8A6]">
            Fee Schedule
          </p>

          <h2 className="font-heading text-5xl font-bold text-white">
            Simple Pricing
          </h2>

          <p className="mt-4 text-slate-400">
            Choose the plan that fits your business.
          </p>
        </div>

        <div className="grid gap-8 lg:grid-cols-3">
          {plans.map((plan) => (
            <motion.div
              key={plan.name}
              whileHover={{ y: -8 }}
              className={`rounded-3xl p-8 border ${
                plan.popular
                  ? "border-[#D9A94E]/50 bg-[#16283F]"
                  : "border-white/10 bg-[#101E30]"
              }`}
            >
              {plan.popular && (
                <div className="mb-5 inline-block rounded-full bg-[#D9A94E] px-4 py-1 text-xs font-bold text-[#0A1522]">
                  MOST POPULAR
                </div>
              )}

              <h3 className="font-heading text-3xl font-bold text-white">
                {plan.name}
              </h3>

              <p className="mt-2 text-slate-400">
                {plan.desc}
              </p>

              <h2 className="mt-8 font-heading text-5xl font-black text-[#D9A94E]">
                {plan.price}
              </h2>

              <ul className="mt-8 space-y-4 text-slate-300">
                {plan.features.map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <span className="text-[#35B8A6]">✓</span> {item}
                  </li>
                ))}
              </ul>

              <Link
                href="/search"
                className={`mt-10 w-full rounded-xl py-3 font-semibold transition-colors ${
                  plan.popular
                    ? "bg-[#D9A94E] text-[#0A1522] hover:bg-[#E5BC6B]"
                    : "bg-white/10 text-white hover:bg-white/15"
                }`}
              >
                Search Tenders
              </Link>
            </motion.div>
          ))}
        </div>

      </div>
    </section>
  );
}
