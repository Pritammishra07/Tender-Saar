"use client";

export default function Background() {
  return (
    <div className="fixed inset-0 -z-50 overflow-hidden bg-[#0A1522]">

      {/* Base */}
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,#16283F_0%,#0D1A2A_35%,#0A1522_100%)]" />

      {/* Aurora — deliberately quieter than the Hero's local aurora, so the Hero reads as the "loud" moment */}
      <div className="absolute -top-64 left-1/2 h-[1100px] w-[1100px] -translate-x-1/2 rounded-full bg-[#D9A94E]/[0.05] blur-[240px]" />

      <div className="absolute -left-72 top-52 h-[700px] w-[700px] rounded-full bg-[#35B8A6]/[0.05] blur-[200px]" />

      <div className="absolute -right-72 top-[900px] h-[700px] w-[700px] rounded-full bg-[#FF7A5C]/[0.03] blur-[200px]" />

      <div className="absolute bottom-[-250px] left-1/2 h-[900px] w-[1200px] -translate-x-1/2 rounded-full bg-[#16283F]/50 blur-[240px]" />

      {/* Grid — evokes a ledger / registry sheet */}
      <div
        className="absolute inset-0 opacity-[0.06]"
        style={{
          backgroundImage: `
          linear-gradient(rgba(242,237,225,.08) 1px,transparent 1px),
          linear-gradient(90deg,rgba(242,237,225,.08) 1px,transparent 1px)
          `,
          backgroundSize: "72px 72px",
        }}
      />

      {/* Noise */}
      <div
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage:
            "radial-gradient(circle,#ffffff 1px,transparent 1px)",
          backgroundSize: "26px 26px",
        }}
      />
    </div>
  );
}
