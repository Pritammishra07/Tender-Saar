import Link from "next/link";
import { ExternalLink, Globe2, Search } from "lucide-react";
import { procurementPortals } from "@/data/portals";

const modeLabel = {
  live: "Live search",
  captcha: "User verification required",
  otp: "Mobile OTP required",
  external: "Official portal link",
};

export default function PortalsPage() {
  return (
    <main className="min-h-screen bg-[#0A1522] px-6 py-24 text-white">
      <div className="mx-auto max-w-6xl">
        <Link href="/" className="text-sm text-slate-300 hover:text-[#D9A94E]">← Back to home</Link>
        <p className="mt-12 font-mono text-xs uppercase tracking-[3px] text-[#D9A94E]">Verified sources</p>
        <h1 className="mt-4 font-heading text-4xl font-bold sm:text-5xl">Government procurement portals</h1>
        <p className="mt-5 max-w-3xl text-slate-400">
          Tender Saar connects each portal only where a reliable, permitted data path exists. Source availability is shown clearly on every portal.
        </p>
        <div className="mt-12 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {procurementPortals.map((portal) => (
            <article key={portal.name} className="rounded-2xl border border-white/10 bg-white/[0.03] p-6">
              <Globe2 className="h-6 w-6 text-[#5FBFB3]" />
              <h2 className="mt-5 font-heading text-xl font-semibold">{portal.name}</h2>
              <p className="mt-3 text-sm leading-6 text-slate-400">{portal.description}</p>
              <span className="mt-5 inline-block rounded-full border border-[#D9A94E]/30 bg-[#D9A94E]/10 px-3 py-1 text-xs text-[#F0D9A0]">
                {modeLabel[portal.mode]}
              </span>
              <div className="mt-6 flex gap-4 text-sm font-medium">
                {portal.mode !== "external" && <Link href="/search" className="flex items-center gap-1.5 text-[#D9A94E] hover:text-[#E5BC6B]"><Search className="h-4 w-4" /> Search</Link>}
                <a href={portal.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1.5 text-slate-300 hover:text-[#5FBFB3]"><ExternalLink className="h-4 w-4" /> Open portal</a>
              </div>
            </article>
          ))}
        </div>
      </div>
    </main>
  );
}
