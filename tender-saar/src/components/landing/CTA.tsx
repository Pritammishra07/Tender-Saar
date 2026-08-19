import Link from "next/link";

export default function CTA() {
  return (
    <section className="bg-[#0A1522] py-20">

      <div className="mx-auto max-w-6xl rounded-[36px] bg-gradient-to-r from-[#D9A94E] to-[#FF7A5C] px-12 py-20 text-center">

        <h2 className="font-heading text-5xl font-black text-[#0A1522]">
          Ready to Win More Government Tenders?
        </h2>

        <p className="mx-auto mt-6 max-w-3xl text-lg text-[#0A1522]/80">
          Join businesses already using AI to discover the right opportunities before everyone else.
        </p>

        <Link href="/start" className="mt-10 inline-block rounded-xl bg-[#0A1522] px-10 py-4 text-lg font-bold text-white transition-colors hover:bg-[#101E30]">
          Build My Tender Profile
        </Link>

      </div>

    </section>
  );
}
