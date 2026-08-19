import Navbar from "@/components/layout/Navbar";
import LiveTicker from "@/components/layout/LiveTicker";
// import Background from "@/components/layout/Background";

import Hero from "@/components/landing/hero/Hero";
import LiveActivity from "@/components/landing/LiveActivity";
import Stats from "@/components/landing/Stats";
import HowItWorks from "@/components/landing/HowItWorks";
import Features from "@/components/landing/Features";
import Pricing from "@/components/landing/Pricing";
import FAQ from "@/components/landing/FAQ";
import DashboardPreview from "@/components/landing/DashboardPreview";
import CTA from "@/components/landing/CTA";
import Footer from "@/components/layout/Footer";

export default function Home() {
  return (
    <main className="relative min-h-screen overflow-x-hidden">

      {/* <Background /> */}

      <Navbar />

      <LiveTicker />

      <Hero />

      <LiveActivity />

      <Stats />

      <HowItWorks />

      <Features />

      <Pricing />

      <FAQ />

      <DashboardPreview />

      <CTA />

      <Footer />

    </main>
  );
}