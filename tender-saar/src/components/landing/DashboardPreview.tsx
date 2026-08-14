"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Building2, Loader2, Search } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Tender = {
  title: string;
  department?: string | null;
  deadline?: string | null;
  reference_number?: string | null;
  source_url?: string | null;
};

export default function DashboardPreview() {
  const [keyword, setKeyword] = useState("");
  const [tenders, setTenders] = useState<Tender[]>([]);
  const [total, setTotal] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function findTenders(event: React.FormEvent) {
    event.preventDefault();
    if (!keyword.trim()) return;

    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ keyword: keyword.trim(), source_site: "GeM Portal" });
      const response = await fetch(`${API_BASE}/tenders/search?${params.toString()}`);
      if (!response.ok) throw new Error("Search failed");
      const data = await response.json();
      setTenders(data.tenders || []);
      setTotal(typeof data.total_available === "number" ? data.total_available : data.count || 0);
    } catch {
      setError("Live search is unavailable right now. Please try again shortly.");
      setTenders([]);
      setTotal(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section id="dashboard" className="bg-[#0A1522] py-20">
      <div className="mx-auto max-w-7xl px-6">
        <div className="mb-12 text-center">
          <p className="mb-4 font-mono text-xs uppercase tracking-[3px] text-[#35B8A6]">Live opportunity workspace</p>
          <h2 className="font-heading text-4xl font-bold text-white sm:text-5xl">What contract should we find for you?</h2>
          <p className="mt-5 text-slate-400">Tell Tender Saar your requirement and see current GeM opportunities—not sample dashboard data.</p>
        </div>

        <div className="rounded-[32px] border border-white/10 bg-gradient-to-br from-[#16283F] to-[#0D1727] p-6 shadow-2xl sm:p-10">
          <form onSubmit={findTenders} className="flex flex-col gap-3 rounded-2xl border border-white/10 bg-[#0A1625] p-3 sm:flex-row">
            <div className="flex flex-1 items-center gap-3 px-3">
              <Search className="h-5 w-5 text-[#D9A94E]" />
              <input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="e.g. solar installation, consultant, civil works" className="w-full bg-transparent py-3 text-white placeholder:text-slate-500 focus:outline-none" />
            </div>
            <button type="submit" disabled={loading || !keyword.trim()} className="flex items-center justify-center gap-2 rounded-xl bg-[#D9A94E] px-6 py-3 font-semibold text-[#0A1522] disabled:opacity-50">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
              Find live contracts
            </button>
          </form>

          {error && <p className="mt-5 rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-200">{error}</p>}
          {!loading && !error && tenders.length === 0 && <p className="py-16 text-center text-slate-400">Start with a requirement above—for example, “consultant” or “solar installation”.</p>}

          {tenders.length > 0 && (
            <div className="mt-8">
              <div className="mb-5 flex flex-wrap items-center justify-between gap-3 text-sm">
                <span className="text-[#5FBFB3]">{total} live GeM opportunities found</span>
                <Link href="/search" className="flex items-center gap-1 text-[#D9A94E] hover:text-[#E5BC6B]">Open full search <ArrowRight className="h-4 w-4" /></Link>
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                {tenders.slice(0, 6).map((tender, index) => (
                  <article key={`${tender.reference_number}-${index}`} className="rounded-2xl border border-white/10 bg-[#101E30] p-5">
                    <p className="font-heading text-lg font-semibold text-white">{tender.title}</p>
                    <div className="mt-3 flex flex-wrap gap-3 text-sm text-slate-400">
                      {tender.department && <span className="flex items-center gap-1"><Building2 className="h-4 w-4" /> {tender.department}</span>}
                      {tender.deadline && <span>Closes: {tender.deadline}</span>}
                    </div>
                    <div className="mt-4 flex items-center justify-between gap-3 text-sm">
                      <span className="font-mono text-slate-500">{tender.reference_number}</span>
                      {tender.source_url && <a href={tender.source_url} target="_blank" rel="noopener noreferrer" className="text-[#D9A94E] hover:text-[#E5BC6B]">View tender</a>}
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
