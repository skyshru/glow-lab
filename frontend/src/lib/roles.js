import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

/** The three demo roles. One list drives the role switcher, the sub-navigation bar and the page titles,
 *  so every role gets the same navigation in the same place. */
export const ROLES = [
  {
    id: "consumer", label: "Consumer", short: "Consumer", home: "/consumer", prefix: "/consumer",
    blurb: "Take product tests and keep a daily skin diary.",
    nav: [
      { to: "/consumer", label: "My studies", end: true },
      { to: "/consumer/diary", label: "Skin diary" },
    ],
  },
  {
    id: "insights", label: "Insights Specialist", short: "Insights", home: "/insights", prefix: "/insights",
    blurb: "Build studies and watch the results come in.",
    nav: [
      { to: "/insights", label: "Dashboard", end: true },
      { to: "/insights/studies", label: "Studies", end: true },
      { to: "/insights/studies/new", label: "New study" },
      { to: "/ai", label: "Glow AI" },
    ],
  },
  {
    id: "scientist", label: "Scientist", short: "Scientist", home: "/scientist", prefix: "/scientist",
    blurb: "Read the Insight Brief and decide what to test.",
    nav: [
      { to: "/scientist", label: "Insight board", end: true },
      { to: "/scientist/brief", label: "Insight Brief" },
      { to: "/ai", label: "Glow AI" },
    ],
  },
];

const KEY = "glowlab.role";
const inArea = (pathname, prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`);

/** Which role's area is on screen. Glow AI (/ai) is shared by two roles, so it keeps the role you came from. */
export function useRole() {
  const { pathname } = useLocation();
  const direct = ROLES.find((r) => inArea(pathname, r.prefix));
  const [remembered, setRemembered] = useState(() => {
    try { return localStorage.getItem(KEY); } catch { return null; }
  });
  useEffect(() => {
    if (!direct) return;
    setRemembered(direct.id);
    try { localStorage.setItem(KEY, direct.id); } catch { /* private mode: the switcher still works */ }
  }, [direct]);
  const shared = inArea(pathname, "/ai") ? ROLES.find((r) => r.id === remembered && r.nav.some((n) => n.to === "/ai")) ?? ROLES[1] : null;
  return direct ?? shared ?? null;
}

/** Browser-tab title for a path, so each screen is announced and findable in history. */
export function titleFor(pathname) {
  const t = [
    [/^\/$/, "Home"], [/^\/design/, "Design system"],
    [/^\/consumer\/test\//, "Product test"], [/^\/consumer\/diary/, "Skin diary"], [/^\/consumer/, "My studies"],
    [/^\/insights\/studies\/new/, "New study"], [/^\/insights\/studies\/\d+\/edit/, "Edit study"], [/^\/insights\/studies/, "Studies"], [/^\/insights/, "Dashboard"],
    [/^\/ai\/formula/, "Glow AI: formula ideas"], [/^\/ai\/ask/, "Glow AI: Ask Glow"], [/^\/ai/, "Glow AI: themes"],
    [/^\/scientist\/brief/, "Insight Brief"], [/^\/scientist/, "Insight board"],
  ].find(([re]) => re.test(pathname));
  return t ? `${t[1]} · Glow Lab` : "Page not found · Glow Lab";
}
