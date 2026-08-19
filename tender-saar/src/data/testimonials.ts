export interface Testimonial {
  id: number;
  quote: string;
  name: string;
  role: string;
}

export const testimonials: Testimonial[] = [
  {
    id: 1,
    quote:
      "We won our first railway contract within a month of using Tender Saar. The AI match score saved us hours of manually screening GeM listings.",
    name: "Rajesh Deshmukh",
    role: "Contractor, Nagpur",
  },
  {
    id: 2,
    quote:
      "Before this, we were missing CPWD tenders that closed while we weren't even looking. Now WhatsApp alerts catch it the same day it's published.",
    name: "Priya Nair",
    role: "MSME Owner, Kochi",
  },
  {
    id: 3,
    quote:
      "The document readiness checklist alone cut our bid-prep time in half. It tells us exactly what's missing before submission.",
    name: "Arvind Sharma",
    role: "Consultant, Jaipur",
  },
];

export const trustLine = "Trusted by MSMEs, contractors & consultants across 12 states";

export const urgencyStat = {
  count: 14,
  label: "tenders closing in the next 48 hours match businesses like yours",
};

export const outcomeStats = [
  { value: "48 hrs", label: "Time to your first matching tender" },
  { value: "6+ hrs/week", label: "Saved screening irrelevant listings" },
  { value: "1,000+", label: "Government portals scanned 24×7" },
  { value: "10,000+", label: "Businesses trust Tender Saar" },
];
