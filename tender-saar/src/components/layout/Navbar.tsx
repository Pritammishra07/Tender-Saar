"use client";

import Link from "next/link";
import { Menu, Stamp } from "lucide-react";

export default function Navbar() {
  return (
    <header className="fixed inset-x-0 top-0 z-50 border-b border-white/10 bg-[#0A1522]/70 backdrop-blur-xl">
      <div className="mx-auto flex h-20 max-w-7xl items-center justify-between px-6">
        <Link href="/" className="flex items-center gap-3">
          {/* Seal mark */}
          <div className="flex h-11 w-11 items-center justify-center rounded-full border border-[#D9A94E]/40 bg-[#D9A94E]/10">
            <Stamp className="h-5 w-5 text-[#D9A94E]" />
          </div>

          <div>
            <h1 className="font-heading text-2xl font-bold text-white">
              Tender
              <span className="text-[#D9A94E]"> Saar</span>
            </h1>

            <p className="-mt-1 font-mono text-[10px] uppercase tracking-[3px] text-slate-500">
              AI Procurement Intelligence
            </p>
          </div>
        </Link>

        <nav className="hidden items-center gap-10 text-sm font-medium text-slate-300 lg:flex">
          <Link href="/#features" className="transition-colors hover:text-[#D9A94E]">
            Features
          </Link>

          <Link href="/#how-it-works" className="transition-colors hover:text-[#D9A94E]">
            How it Works
          </Link>

          <Link href="/#pricing" className="transition-colors hover:text-[#D9A94E]">
            Pricing
          </Link>

          <Link href="/#faq" className="transition-colors hover:text-[#D9A94E]">
            FAQ
          </Link>

          <Link
            href="/search"
            className="transition-colors hover:text-[#D9A94E]"
          >
            Search Tenders
          </Link>

          <Link href="/portals" className="transition-colors hover:text-[#D9A94E]">
            Portals
          </Link>
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <Link href="/portals" className="rounded-xl px-4 py-2 text-white hover:bg-white/10">Portal Directory</Link>
          <Link href="/start" className="rounded-xl bg-[#D9A94E] px-6 py-2 text-[#0A1522] hover:bg-[#E5BC6B]">Start Free</Link>
        </div>

        <button className="lg:hidden text-white">
          <Menu />
        </button>
      </div>
    </header>
  );
}
