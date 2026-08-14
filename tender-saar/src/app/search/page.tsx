"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { Search, Stamp, ExternalLink, Calendar, Building2, Loader2, FileSearch, FileDown, Globe2} from "lucide-react";
import { procurementPortals } from "@/data/portals";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type KeyPoints = {
  bid_end_date?: string | null;
  estimated_value_or_emd?: string | null;
  minimum_turnover_required?: string | null;
  experience_required?: string | null;
  documents_required?: string[] | null;
  key_eligibility_notes?: string | null;
};

type Tender = {
  id?: string;
  title: string;
  department?: string | null;
  deadline?: string | null;
  location?: string | null;
  reference_number?: string | null;
  description?: string | null;
  source_url?: string | null;
  source_site?: string | null;
  portal_url?: string | null;
  document_id?: string | null;
  key_points?: KeyPoints | null;
};

function deadlineTimestamp(value?: string | null) {
  if (!value) return null;

  // GeM uses day-month-year dates, which JavaScript does not parse reliably.
  const gemMatch = value.trim().match(/^(\d{1,2})-(\d{1,2})-(\d{4})\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*(AM|PM)?$/i);
  let deadline: Date;
  if (gemMatch) {
    const [, day, month, year, rawHour, minute, meridiem] = gemMatch;
    let hour = Number(rawHour);
    if (meridiem) {
      if (hour === 12) hour = 0;
      if (meridiem.toUpperCase() === "PM") hour += 12;
    }
    deadline = new Date(Number(year), Number(month) - 1, Number(day), hour, Number(minute));
  } else {
    deadline = new Date(value);
  }
  const timestamp = deadline.getTime();
  return Number.isNaN(timestamp) ? null : timestamp;
}

function tenderBudget(tender: Tender) {
  const value = tender.key_points?.estimated_value_or_emd;
  if (!value) return null;

  const normalized = value.replace(/,/g, "").toLowerCase();
  const match = normalized.match(/(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)/);
  if (!match) return null;

  let amount = Number(match[1]);
  if (normalized.includes("crore") || normalized.includes("cr")) amount *= 10_000_000;
  else if (normalized.includes("lakh") || normalized.includes("lac")) amount *= 100_000;
  else if (normalized.includes("thousand")) amount *= 1_000;

  return /\bemd\b/.test(normalized) ? amount * 50 : amount;
}

export default function SearchPage() {
  const [keyword, setKeyword] = useState("");
  const [department, setDepartment] = useState("");
  const [portal, setPortal] = useState("");
  const [tenders, setTenders] = useState<Tender[]>([]);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalAvailable, setTotalAvailable] = useState<number | null>(null);
  const [hasMore, setHasMore] = useState(false);
  // const [minimumBidTime, setMinimumBidTime] = useState("0");
  // const [sortBy, setSortBy] = useState<"time" | "budget">("time");
  const [eprocSessionId, setEprocSessionId] = useState<string | null>(null);
  const [eprocCaptchaImage, setEprocCaptchaImage] = useState<string | null>(null);
  const [eprocCaptcha, setEprocCaptcha] = useState("");
  const [verifyingCaptcha, setVerifyingCaptcha] = useState(false);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // const minimumHours = Number(minimumBidTime);
  const preparedTenders = useMemo(() => {
    const now = Date.now();
    return tenders.map((tender) => {
      const deadline = deadlineTimestamp(tender.deadline ?? tender.key_points?.bid_end_date);
      const deadlineGroup = deadline === null ? 2 : deadline > now ? 0 : 1;
      return {
        tender,
        deadline,
        deadlineGroup,
        hoursRemaining: deadline === null ? null : (deadline - now) / (1000 * 60 * 60),
        budget: tenderBudget(tender),
      };
    });
  }, [tenders]);

  const filteredTenderData = useMemo(
  () =>
    [...preparedTenders].sort((left, right) => {
      if (left.deadlineGroup !== right.deadlineGroup) {
        return left.deadlineGroup - right.deadlineGroup;
      }

      // Future tenders: latest deadline first
      if (left.deadlineGroup === 0) {
        return (right.deadline ?? 0) - (left.deadline ?? 0);
      }

      // Keep expired/invalid tenders in their existing order
      return 0;
    }),
  [preparedTenders],
);

const filteredTenders = useMemo(
  () => filteredTenderData.map(({ tender }) => tender),
  [filteredTenderData],
);

  async function handleSearch(e?: React.FormEvent, page = 1) {
    e?.preventDefault();
    setLoading(true);
    setError(null);
    setSearched(true);
    setCurrentPage(page);

    const selectedPortal = procurementPortals.find((item) => item.name === portal);
    if (selectedPortal?.mode === "captcha") {
      try {
        const response = await fetch(`${API_BASE}/eprocurement/captcha`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ keyword: keyword.trim(), portal: selectedPortal?.name }),
        });
        if (!response.ok) throw new Error("CAPTCHA request failed");
        const data = await response.json();
        setEprocSessionId(data.session_id);
        setEprocCaptchaImage(data.captcha_image);
        setTenders([]);
      } catch {
        setError("Could not load the eProcurement CAPTCHA. Please try again.");
      } finally {
        setLoading(false);
      }
      return;
    }
    if (selectedPortal && selectedPortal.mode !== "live") {
      setTenders([]);
      setError(`${selectedPortal.name} requires its official portal flow. Open the portal from the source catalogue to continue.`);
      setLoading(false);
      return;
    }

    try {
      const params = new URLSearchParams();
      if (keyword.trim()) params.set("keyword", keyword.trim());
      if (department.trim()) params.set("department", department.trim());
      if (portal) params.set("source_site", portal);
      if (portal === "GeM Portal") params.set("page", String(page));

      const res = await fetch(`${API_BASE}/tenders/search?${params.toString()}`);
      if (!res.ok) throw new Error(`Server responded ${res.status}`);
      const data = await res.json();
      setTenders(data.tenders || []);
      setTotalAvailable(typeof data.total_available === "number" ? data.total_available : null);
      setHasMore(Boolean(data.has_more));
    } catch (err) {
      setError("Couldn't reach the tender server. Make sure the backend is running.");
      setTenders([]);
      setTotalAvailable(null);
      setHasMore(false);
    } finally {
      setLoading(false);
    }
  }

  async function verifyEProcurementCaptcha(event: React.FormEvent) {
    event.preventDefault();
    if (!eprocSessionId || !eprocCaptcha.trim()) return;
    setVerifyingCaptcha(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/eprocurement/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: eprocSessionId, captcha: eprocCaptcha.trim() }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Verification failed");
      setTenders(data.tenders || []);
      setTotalAvailable(null);
      setHasMore(false);
      setEprocSessionId(null);
      setEprocCaptchaImage(null);
      setEprocCaptcha("");
    } catch (verificationError) {
      setError(verificationError instanceof Error ? verificationError.message : "Verification failed. Please request a new CAPTCHA.");
    } finally {
      setVerifyingCaptcha(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#0A1522] pb-24">
      {/* Header */}
      <header className="border-b border-white/10 bg-[#0A1522]/90 backdrop-blur-xl">
        <div className="mx-auto flex h-20 max-w-6xl items-center justify-between px-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-full border border-[#D9A94E]/40 bg-[#D9A94E]/10">
              <Stamp className="h-5 w-5 text-[#D9A94E]" />
            </div>
            <div>
              <h1 className="font-heading text-2xl font-bold text-white">
                Tender<span className="text-[#D9A94E]"> Saar</span>
              </h1>
              <p className="-mt-1 font-mono text-[10px] uppercase tracking-[3px] text-slate-500">
                Search &amp; Discover
              </p>
            </div>
          </Link>
          <Link
            href="/"
            className="text-sm font-medium text-slate-300 transition-colors hover:text-[#D9A94E]"
          >
            ← Back to Home
          </Link>
        </div>
      </header>

      {/* Search form */}
      <section className="mx-auto max-w-4xl px-6 pt-16 text-center">
        <h2 className="font-heading text-3xl font-bold text-white sm:text-4xl">
          Find tenders that match your business
        </h2>
        <p className="mt-3 text-slate-400">
          Search across every government tender we&apos;ve indexed, by keyword or department.
        </p>
        <Link href="/portals" className="mt-3 inline-block text-sm text-[#5FBFB3] hover:text-[#86d9cf]">
          Browse verified procurement portals →
        </Link>

        <form
          onSubmit={handleSearch}
          className="mx-auto mt-10 flex flex-col gap-3 rounded-2xl border border-white/10 bg-white/[0.03] p-3 sm:flex-row"
        >
          <div className="flex flex-1 items-center gap-2 rounded-xl bg-white/5 px-4 py-3">
            <Search className="h-4 w-4 shrink-0 text-slate-500" />
            <input
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              placeholder="e.g. construction, medical, IT services"
              className="w-full bg-transparent text-sm text-white placeholder:text-slate-500 focus:outline-none"
            />
          </div>
          <div className="flex flex-1 items-center gap-2 rounded-xl bg-white/5 px-4 py-3">
            <Globe2 className="h-4 w-4 shrink-0 text-slate-500" />
            <select
              value={portal}
              onChange={(e) => setPortal(e.target.value)}
              className="w-full appearance-none bg-transparent text-sm text-white focus:outline-none"
            >
              <option value="" className="bg-[#0A1522]">All portals</option>
              {procurementPortals.map((portalItem) => (
                <option key={portalItem.name} value={portalItem.name} className="bg-[#0A1522]">
                  {portalItem.name}{portalItem.mode === "live" ? " — Live" : " — Official portal"}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-1 items-center gap-2 rounded-xl bg-white/5 px-4 py-3">
            <Building2 className="h-4 w-4 shrink-0 text-slate-500" />
            <input
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="Department (optional)"
              className="w-full bg-transparent text-sm text-white placeholder:text-slate-500 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl bg-[#D9A94E] px-8 py-3 text-sm font-semibold text-[#0A1522] transition-colors hover:bg-[#E5BC6B] disabled:opacity-60"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Search
          </button>
        </form>
  
        {eprocCaptchaImage && (
          <form onSubmit={verifyEProcurementCaptcha} className="mx-auto mt-5 max-w-xl rounded-2xl border border-[#D9A94E]/30 bg-[#D9A94E]/[0.06] p-5 text-left">
            <p className="text-sm font-semibold text-[#F0D9A0]">Verify eProcurement CAPTCHA</p>
            <p className="mt-1 text-xs text-slate-400">Enter the code shown by the official eProcurement portal. This session expires in 5 minutes.</p>
            <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
              <img src={eprocCaptchaImage} alt="Official eProcurement CAPTCHA" className="h-12 w-auto rounded border border-white/10 bg-white" />
              <input value={eprocCaptcha} onChange={(event) => setEprocCaptcha(event.target.value)} placeholder="Enter CAPTCHA" className="flex-1 rounded-xl bg-white/10 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:outline-none" />
              <button type="submit" disabled={verifyingCaptcha || !eprocCaptcha.trim()} className="rounded-xl bg-[#D9A94E] px-5 py-3 text-sm font-semibold text-[#0A1522] disabled:opacity-50">{verifyingCaptcha ? "Verifying…" : "Show contracts"}</button>
            </div>
          </form>
        )}
      </section>

      {/* Results */}
      <section className="mx-auto mt-14 max-w-4xl px-6">
        {error && (
          <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
            {error}
          </div>
        )}

        {!loading && searched && !error && tenders.length === 0 && (
          <div className="flex flex-col items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.03] py-16 text-center">
            <FileSearch className="h-8 w-8 text-slate-600" />
            <p className="text-slate-400">No tenders matched that search. Try a different keyword.</p>
          </div>
        )}

        {tenders.length > 0 && (
          <p className="mb-4 text-sm text-slate-500">
            {totalAvailable ? `${totalAvailable} live tenders available — ` : ""}{filteredTenders.length} tender{filteredTenders.length !== 1 ? "s" : ""} shown
          </p>
        )}

       

        <div className="flex flex-col gap-5">
          {filteredTenders.map((t, i) => (
            <article
              key={t.id || i}
              className="group relative overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03] p-6 shadow-[0_1px_0_rgba(255,255,255,0.03)] transition-all duration-300 hover:-translate-y-0.5 hover:border-[#D9A94E]/40 hover:bg-white/[0.05] hover:shadow-[0_8px_30px_rgba(217,169,78,0.08)]"
            >
              {/* subtle top accent bar that appears on hover */}
              <div className="absolute inset-x-0 top-0 h-[2px] scale-x-0 bg-gradient-to-r from-[#D9A94E] to-[#5FBFB3] transition-transform duration-300 group-hover:scale-x-100" />

              <div className="flex flex-wrap items-start justify-between gap-3">
                <h3 className="font-heading text-lg font-semibold leading-snug text-white transition-colors group-hover:text-[#F0D9A0]">
                  {t.title}
                </h3>
                {t.source_site && (
                  <span className="shrink-0 rounded-full border border-[#5FBFB3]/30 bg-[#5FBFB3]/10 px-3 py-1 text-xs font-medium tracking-wide text-[#5FBFB3]">
                    {t.source_site}
                  </span>
                )}
              </div>

              <div className="mt-3.5 flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-400">
                {t.department && (
                  <span className="flex items-center gap-1.5">
                    <Building2 className="h-3.5 w-3.5 text-slate-500" /> {t.department}
                  </span>
                )}
                {t.deadline && (
                  <span className="flex items-center gap-1.5">
                    <Calendar className="h-3.5 w-3.5 text-slate-500" /> {t.deadline}
                  </span>
                )}
                {t.location && <span className="text-slate-500">{t.location}</span>}
              </div>

              {t.description && (
                <p className="mt-3.5 text-sm leading-relaxed text-slate-300">{t.description}</p>
              )}

              {t.key_points && (
                <div className="mt-5 grid grid-cols-1 gap-x-6 gap-y-2.5 rounded-xl border border-[#D9A94E]/10 bg-[#D9A94E]/[0.04] p-4 text-xs text-slate-300 sm:grid-cols-2">
                  {t.key_points.bid_end_date && (
                    <p><span className="font-medium text-[#D9A94E]">Bid End:</span> {t.key_points.bid_end_date}</p>
                  )}
                  {t.key_points.estimated_value_or_emd && (
                    <p><span className="font-medium text-[#D9A94E]">Value/EMD:</span> {t.key_points.estimated_value_or_emd}</p>
                  )}
                  {t.key_points.minimum_turnover_required && (
                    <p><span className="font-medium text-[#D9A94E]">Turnover Req:</span> {t.key_points.minimum_turnover_required}</p>
                  )}
                  {t.key_points.experience_required && (
                    <p><span className="font-medium text-[#D9A94E]">Experience:</span> {t.key_points.experience_required}</p>
                  )}
                </div>
              )}

              <div className="mt-5 flex items-center justify-between border-t border-white/5 pt-4">
                <span className="font-mono text-xs text-slate-600">{t.reference_number}</span>
                <div className="flex flex-wrap items-center justify-end gap-3 text-sm font-medium">
                  {t.portal_url && (
                    <a
                      href={t.portal_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1.5 text-slate-300 transition-colors hover:text-[#5FBFB3]"
                    >
                      View Portal <Globe2 className="h-3.5 w-3.5" />
                    </a>
                  )}
                  {t.source_url && (
                    <a
                      href={t.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1.5 text-[#D9A94E] transition-all hover:gap-2.5 hover:text-[#E5BC6B]"
                    >
                      View Tender <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  )}
                  {t.id ? (
                    <a
                      href={`${API_BASE}/tenders/${t.id}/summary.pdf`}
                      className="flex items-center gap-1.5 text-[#5FBFB3] transition-colors hover:text-[#86d9cf]"
                    >
                      PDF Summary <FileDown className="h-3.5 w-3.5" />
                    </a>
                  ) : t.document_id ? (
                    <a
                      href={`${API_BASE}/tenders/gem/${t.document_id}/summary.pdf?${new URLSearchParams({ title: t.title }).toString()}`}
                      className="flex items-center gap-1.5 text-[#5FBFB3] transition-colors hover:text-[#86d9cf]"
                    >
                      PDF Summary <FileDown className="h-3.5 w-3.5" />
                    </a>
                  ) : null}
                </div>
              </div>
            </article>
          ))}
        </div>
        {portal === "GeM Portal" && searched && !error && (currentPage > 1 || hasMore) && (
          <div className="mt-10 flex items-center justify-center gap-4">
            <button
              type="button"
              disabled={loading || currentPage === 1}
              onClick={() => handleSearch(undefined, currentPage - 1)}
              className="rounded-xl border border-white/15 px-5 py-2.5 text-sm font-medium text-white disabled:opacity-40"
            >
              Previous
            </button>
            <span className="text-sm text-slate-400">Page {currentPage}</span>
            <button
              type="button"
              disabled={loading || !hasMore}
              onClick={() => handleSearch(undefined, currentPage + 1)}
              className="rounded-xl bg-[#D9A94E] px-5 py-2.5 text-sm font-semibold text-[#0A1522] disabled:opacity-40"
            >
              Next results
            </button>
          </div>
        )}
      </section>
    </main>
  );
}
