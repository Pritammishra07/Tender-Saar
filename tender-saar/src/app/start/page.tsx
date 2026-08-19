"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ArrowRight, Building2, MapPin, Search } from "lucide-react";

export default function StartPage() {
  const router = useRouter();
  const [keywords, setKeywords] = useState("");
  const [department, setDepartment] = useState("");
  const [location, setLocation] = useState("");

  function continueToSearch(event: React.FormEvent) {
    event.preventDefault();
    const preference = { keywords, department, location, savedAt: new Date().toISOString() };
    localStorage.setItem("tender-saar-preferences", JSON.stringify(preference));
    const params = new URLSearchParams();
    if (keywords.trim()) params.set("keyword", keywords.trim());
    if (department.trim()) params.set("department", department.trim());
    router.push(`/search?${params.toString()}`);
  }

  return (
    <main className="min-h-screen bg-[#0A1522] px-6 py-20 text-white">
      <div className="mx-auto max-w-2xl">
        <Link href="/" className="text-sm text-slate-300 hover:text-[#D9A94E]">← Back to home</Link>
        <p className="mt-14 font-mono text-xs uppercase tracking-[3px] text-[#D9A94E]">Build your tender profile</p>
        <h1 className="mt-4 font-heading text-4xl font-bold sm:text-5xl">What contracts should Tender Saar watch for?</h1>
        <p className="mt-5 text-slate-400">Start with the work you want. Your preferences stay in this browser until account-based alerts are enabled.</p>
        <form onSubmit={continueToSearch} className="mt-10 space-y-5 rounded-3xl border border-white/10 bg-white/[0.03] p-6 sm:p-8">
          <label className="block text-sm font-medium text-slate-200">Services, products, or contract keywords
            <div className="mt-2 flex items-center gap-3 rounded-xl bg-white/5 px-4">
              <Search className="h-5 w-5 text-[#D9A94E]" />
              <input value={keywords} onChange={(event) => setKeywords(event.target.value)} required placeholder="e.g. solar EPC, IT consultant, civil works" className="w-full bg-transparent py-4 text-white placeholder:text-slate-500 focus:outline-none" />
            </div>
          </label>
          <label className="block text-sm font-medium text-slate-200">Preferred department <span className="text-slate-500">(optional)</span>
            <div className="mt-2 flex items-center gap-3 rounded-xl bg-white/5 px-4">
              <Building2 className="h-5 w-5 text-[#5FBFB3]" />
              <input value={department} onChange={(event) => setDepartment(event.target.value)} placeholder="e.g. Ministry of Defence" className="w-full bg-transparent py-4 text-white placeholder:text-slate-500 focus:outline-none" />
            </div>
          </label>
          <label className="block text-sm font-medium text-slate-200">Preferred location <span className="text-slate-500">(optional)</span>
            <div className="mt-2 flex items-center gap-3 rounded-xl bg-white/5 px-4">
              <MapPin className="h-5 w-5 text-[#FF7A5C]" />
              <input value={location} onChange={(event) => setLocation(event.target.value)} placeholder="e.g. Delhi, pan India" className="w-full bg-transparent py-4 text-white placeholder:text-slate-500 focus:outline-none" />
            </div>
          </label>
          <button type="submit" className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#D9A94E] py-4 font-bold text-[#0A1522] hover:bg-[#E5BC6B]">Find matching contracts <ArrowRight className="h-5 w-5" /></button>
        </form>
      </div>
    </main>
  );
}
