"use client";

import HeroContent from "./HeroContent";
import HeroDashboard from "./HeroDashboard";

export default function Hero() {
  return (
    <section className="relative overflow-hidden">

      {/* Aurora Background */}

      <div className="absolute inset-0 -z-10 overflow-hidden">

        <div className="absolute left-1/2 top-[-260px] h-[950px] w-[950px] -translate-x-1/2 rounded-full bg-[#D9A94E]/[0.18] blur-[170px]" />

        <div className="absolute -left-72 top-20 h-[700px] w-[700px] rounded-full bg-[#35B8A6]/[0.16] blur-[170px]" />

        <div className="absolute -right-72 top-32 h-[700px] w-[700px] rounded-full bg-[#FF7A5C]/[0.13] blur-[170px]" />

        <div className="absolute right-1/4 top-1/3 h-[500px] w-[500px] rounded-full bg-[#D9A94E]/[0.08] blur-[160px]" />

        <div
          className="absolute inset-0 opacity-[0.04]"
          style={{
            backgroundImage: `
              linear-gradient(rgba(242,237,225,.08) 1px, transparent 1px),
              linear-gradient(90deg, rgba(242,237,225,.08) 1px, transparent 1px)
            `,
            backgroundSize: "70px 70px",
          }}
        />

      </div>

      <div className="relative mx-auto flex min-h-screen max-w-[1500px] flex-col items-start justify-center gap-16 px-8 pt-20 pb-28 lg:flex-row lg:items-start">

        <HeroContent />

        <HeroDashboard />

      </div>

    </section>
  );
}
