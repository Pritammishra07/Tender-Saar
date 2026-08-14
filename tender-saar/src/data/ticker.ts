export interface TickerItem {
  id: number;
  type: "match" | "new" | "deadline" | "alert";
  text: string;
}

export const tickerItems: TickerItem[] = [
  { id: 1, type: "match", text: "CPWD Electrical Contract matched · 94% fit" },
  { id: 2, type: "new", text: "New tender published — Indian Railways, ₹3.2 Cr" },
  { id: 3, type: "deadline", text: "14 tenders closing in the next 48 hours" },
  { id: 4, type: "match", text: "GeM Computer Supply Tender matched · 92% fit" },
  { id: 5, type: "alert", text: "WhatsApp alert sent to 212 businesses" },
  { id: 6, type: "new", text: "New tender published — CPWD, HVAC Installation, ₹2.4 Cr" },
  { id: 7, type: "match", text: "NHAI Highway Project matched · 97% fit" },
  { id: 8, type: "deadline", text: "Bengaluru IT tender closes in 3 days" },
  { id: 9, type: "new", text: "New tender published — BSNL, Fiber Installation, ₹3.15 Cr" },
  { id: 10, type: "alert", text: "97.8% duplicate-free accuracy this week" },
];
