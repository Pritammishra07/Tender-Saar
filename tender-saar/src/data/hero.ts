export interface DashboardStat {
  label: string;
  value: string;
  growth: string;
}

export interface TenderMatch {
  id: number;
  department: string;
  title: string;
  amount: string;
  location: string;
  match: number;
  deadline: string;
  category: string;
}

export interface NotificationItem {
  id: number;
  type: "match" | "new" | "document";
  title: string;
  subtitle: string;
  time: string;
}

export const heroData = {
  badge: "AI Powered Government Procurement",

  title: {
    line1: "Real Contractors",
    highlight: "Bid to Win.",
    brand: "Tender Saar",
    line2: "Makes Sure They Never Wait to Do It.",
  },

  description:
    "AI-matched, high-value government contracts — ranked by fit, not buried in a list of everything else. Built for contractors managing multiple bids at once, not businesses hunting for their first one.",

  buttons: {
    primary: "Start Free",
    secondary: "Watch Demo",
  },

  trust: [
    "CPPP",
    "GeM",
    "Railways",
    "CPWD",
    "State Portals",
  ],

  dashboardStats: [
    {
      label: "Today's Tenders",
      value: "4,281",
      growth: "+18%",
    },
    {
      label: "AI Matches",
      value: "612",
      growth: "+12%",
    },
    {
      label: "Departments",
      value: "42",
      growth: "+5",
    },
    {
      label: "Success Rate",
      value: "94%",
      growth: "+3%",
    },
  ] as DashboardStat[],

  tenders: [
    {
      id: 1,
      department: "Indian Railways",
      title: "Electrical Maintenance Contract",
      amount: "₹4.8 Cr",
      location: "Delhi",
      match: 98,
      deadline: "3 Days",
      category: "Electrical",
    },
    {
      id: 2,
      department: "CPWD",
      title: "HVAC Installation",
      amount: "₹2.4 Cr",
      location: "Mumbai",
      match: 96,
      deadline: "5 Days",
      category: "Mechanical",
    },
    {
      id: 3,
      department: "GeM",
      title: "Computer Supply Tender",
      amount: "₹86 Lakh",
      location: "Bengaluru",
      match: 92,
      deadline: "7 Days",
      category: "IT",
    },
    {
      id: 4,
      department: "BSNL",
      title: "Fiber Installation",
      amount: "₹3.15 Cr",
      location: "Karnataka",
      match: 89,
      deadline: "6 Days",
      category: "Telecom",
    },
  ] as TenderMatch[],

  notifications: [
    {
      id: 1,
      type: "match",
      title: "AI Match Found",
      subtitle: "94% match — Electrical Works, CPWD",
      time: "2 min ago",
    },
    {
      id: 2,
      type: "new",
      title: "New Tender Published",
      subtitle: "₹3.20 Cr — CPWD, Delhi",
      time: "5 min ago",
    },
    {
      id: 3,
      type: "document",
      title: "Document Ready",
      subtitle: "BOQ & NIT auto-prepared",
      time: "8 min ago",
    },
  ] as NotificationItem[],
};
