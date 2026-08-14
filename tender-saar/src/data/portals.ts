export type PortalMode = "live" | "captcha" | "external";

export type ProcurementPortal = {
  name: string;
  url: string;
  mode: PortalMode;
  description: string;
};

export const procurementPortals: ProcurementPortal[] = [
  {
    name: "GeM Portal",
    url: "https://bidplus.gem.gov.in/all-bids",
    mode: "live",
    description: "Live keyword search is available in Tender Saar.",
  },
  {
    name: "eProcurement Govt of India",
    url: "https://eprocure.gov.in/eprocure/app?page=FrontEndAdvancedSearch&service=page",
    mode: "captcha",
    description: "Official search requires a user CAPTCHA verification.",
  },
  {
    name: "CPPP ePublishing",
    url: "https://eprocure.gov.in/epublish/app",
    mode: "captcha",
    description: "Live search is available after official CAPTCHA verification.",
  },
  {
    name: "Indian Railways IREPS",
    url: "https://www.ireps.gov.in/epsn/jsp/index.jsp",
    mode: "external",
    description: "Open the official Indian Railways procurement portal.",
  },
  {
    name: "CPWD eTendering",
    url: "https://etenders.gov.in/eprocure/app",
    mode: "captcha",
    description: "Live search is available after official CAPTCHA verification.",
  },
  {
    name: "Defence eProcurement",
    url: "https://defproc.gov.in/",
    mode: "captcha",
    description: "Live search is available after official CAPTCHA verification.",
  },
];
