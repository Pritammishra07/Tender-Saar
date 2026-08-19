import Link from "next/link";

export default function Footer() {
  return (
    <footer className="border-t border-white/10 bg-[#0A1522] py-14">

      <div className="mx-auto grid max-w-7xl gap-10 px-6 md:grid-cols-4">

        <div>
          <h2 className="font-heading text-3xl font-black text-white">
            Tender <span className="text-[#D9A94E]">Saar</span>
          </h2>

          <p className="mt-4 text-slate-400">
            AI Powered Government Tender Discovery Platform.
          </p>
        </div>

        <div>
          <h4 className="mb-4 font-bold text-white">
            Product
          </h4>

          <div className="space-y-3 text-slate-400">
            <Link href="#" className="block transition-colors hover:text-[#D9A94E]">Features</Link>
            <Link href="#" className="block transition-colors hover:text-[#D9A94E]">Pricing</Link>
            <Link href="#" className="block transition-colors hover:text-[#D9A94E]">Dashboard</Link>
          </div>
        </div>

        <div>
          <h4 className="mb-4 font-bold text-white">
            Company
          </h4>

          <div className="space-y-3 text-slate-400">
            <Link href="#" className="block transition-colors hover:text-[#D9A94E]">About</Link>
            <Link href="#" className="block transition-colors hover:text-[#D9A94E]">Contact</Link>
            <Link href="#" className="block transition-colors hover:text-[#D9A94E]">Privacy</Link>
          </div>
        </div>

        <div>
          <h4 className="mb-4 font-bold text-white">
            Support
          </h4>

          <p className="text-slate-400">
            support@tendersaar.in
          </p>
        </div>

      </div>

      <div className="mt-12 border-t border-white/10 pt-8 text-center text-slate-500">
        © 2026 Tender Saar. All rights reserved.
      </div>

    </footer>
  );
}
