"use client";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

const faqs = [
  {
    q: "How does Tender Saar work?",
    a: "Tender Saar continuously scans government portals and uses AI to match tenders with your business profile.",
  },
  {
    q: "Will I get instant notifications?",
    a: "Yes. Email notifications are included, with WhatsApp support in paid plans.",
  },
  {
    q: "Which portals are supported?",
    a: "CPPP, GeM, Railways, CPWD and additional government procurement portals.",
  },
  {
    q: "Can I cancel anytime?",
    a: "Yes. You can upgrade, downgrade or cancel your subscription anytime.",
  },
];

export default function FAQ() {
  return (
    <section id="faq" className="bg-[#0A1522] py-20">
      <div className="mx-auto max-w-4xl px-6">

        <p className="mb-4 text-center font-mono text-xs uppercase tracking-[3px] text-[#D9A94E]">
          Public Notice
        </p>

        <h2 className="mb-14 text-center font-heading text-5xl font-bold text-white">
          Frequently Asked Questions
        </h2>

        <Accordion className="space-y-4">
          {faqs.map((faq, index) => (
            <AccordionItem
              key={index}
              value={`item-${index}`}
              className="rounded-2xl border border-white/10 bg-[#101E30] px-6"
            >
              <AccordionTrigger className="text-left text-lg text-white hover:text-[#D9A94E]">
                {faq.q}
              </AccordionTrigger>

              <AccordionContent className="text-slate-400">
                {faq.a}
              </AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>

      </div>
    </section>
  );
}
