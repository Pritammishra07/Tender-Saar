"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Activity, ArrowRight, ExternalLink, Loader2, Search } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Tender = {
  title: string;
  department?: string | null;
  reference_number?: string | null;
  source_url?: string | null;
};

export default function HeroDashboard() {
  const [tenders, setTenders] = useState<Tender[]>([]);
  const [total, setTotal] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadLiveTenders() {
      try {
        const response = await fetch(`${API_BASE}/tenders/dashboard`);
        if (!response.ok) return;
        const data = await response.json();
        setTenders((data.tenders || []).slice(0, 4));
        setTotal(typeof data.total_available === "number" ? data.total_available : null);
      } catch {
        // The main search experience remains available if live data is temporarily unavailable.
      } finally {
        setLoading(false);
      }
    }
    loadLiveTenders();
  }, []);

  return (
    <div className="w-full max-w-[680px] rounded-[32px] border border-[#D9A94E]/10 bg-gradient-to-br from-[#16283F] via-[#0F1C2E] to-[#0A1625] p-7 shadow-[0_20px_80px_rgba(0,0,0,0.45)]">
      <div className="mb-6 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#D9A94E]/15"><Search size={15} className="text-[#D9A94E]" /></div>
          <div><h2 className="font-heading text-lg font-bold text-white">Live tender dashboard</h2><p className="text-xs text-slate-500">Current GeM opportunities</p></div>
        </div>
        <span className="rounded-full bg-[#35B8A6] px-3.5 py-1.5 font-mono text-[10px] font-bold tracking-wide text-[#0A1522]">LIVE</span>
      </div>

      {loading ? (
        <div className="flex h-64 flex-col items-center justify-center rounded-2xl border border-white/5 bg-[#101E30] text-slate-400"><Loader2 className="mb-3 h-6 w-6 animate-spin text-[#D9A94E]" /> Loading current opportunities…</div>
      ) : tenders.length === 0 ? (
        <div className="flex h-64 items-center justify-center rounded-2xl border border-white/5 bg-[#101E30] px-6 text-center text-sm text-slate-400">Current opportunities are temporarily unavailable. Live keyword search remains available.</div>
      ) : (
        <div className="space-y-2.5">
          {tenders.map((tender, index) => (
            <article key={`${tender.reference_number}-${index}`} className="flex items-center justify-between gap-4 rounded-xl border border-white/5 bg-[#101E30] px-4 py-3">
              <div className="min-w-0"><p className="truncate text-sm font-semibold text-white">{tender.title}</p><p className="mt-0.5 truncate font-mono text-[11px] uppercase tracking-wide text-slate-500">{tender.department || "GeM Portal"}</p></div>
              {tender.source_url && <a href={tender.source_url} target="_blank" rel="noopener noreferrer" className="shrink-0 rounded-lg bg-[#D9A94E]/15 p-2 text-[#D9A94E] hover:bg-[#D9A94E]/25"><ExternalLink className="h-4 w-4" /></a>}
            </article>
          ))}
        </div>
      )}

      <div className="mt-5 flex items-center justify-between rounded-2xl border border-white/5 bg-[#101E30] p-4">
        <div><p className="font-mono text-[11px] uppercase tracking-[2px] text-slate-500">Live opportunities found</p><p className="mt-1 font-heading text-2xl font-bold text-white">{total?.toLocaleString() || "—"}</p></div>
        <Link href="/search" className="flex items-center gap-1.5 text-sm font-medium text-[#D9A94E] hover:text-[#E5BC6B]">Search your requirement <ArrowRight className="h-4 w-4" /></Link>
      </div>
      <div className="mt-5 flex justify-center"><span className="flex items-center gap-2 rounded-full border border-white/10 bg-[#16283F] px-5 py-2.5 text-xs font-semibold text-slate-200"><Activity size={13} className="text-[#35B8A6]" /> Live source: GeM</span></div>
    </div>
  );
}
