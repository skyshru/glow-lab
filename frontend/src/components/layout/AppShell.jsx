import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { ROLES, titleFor, useRole } from "../../lib/roles.js";
import ErrorBoundary from "../ui/ErrorBoundary.jsx";

const pill = ({ isActive }) =>
  `inline-flex min-h-[44px] items-center rounded-full px-4 text-sm font-medium ${isActive ? "bg-ink text-cream-50" : "border border-control bg-cream-50 hover:bg-cream-100"}`;

/** Demo role switcher: three links, one per role. The current role is marked with aria-current, not colour alone. */
function RoleSwitcher({ active }) {
  return (
    <nav aria-label="Switch demo role" className="flex items-center gap-2">
      <span className="hidden text-xs font-semibold uppercase tracking-[0.18em] text-ink-soft md:inline" aria-hidden="true">Demo role</span>
      <ul className="flex rounded-full border border-control bg-cream-50 p-1">
        {ROLES.map((r) => {
          const on = active?.id === r.id;
          return (
            <li key={r.id}>
              <Link
                to={r.home}
                aria-current={on ? "page" : undefined}
                aria-label={on ? `${r.label} (current role)` : r.label}
                className={`inline-flex min-h-[40px] items-center rounded-full px-3 text-sm font-medium sm:px-4 ${on ? "bg-ink text-cream-50" : "hover:bg-peach-200"}`}
              >
                {r.short}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

/** The same bar, in the same place, for every role. Only the links change.
 *  On a phone it is one swipeable row (so the header stays short); from tablet width up it wraps. */
function RoleNav({ role }) {
  return (
    <nav aria-label={`${role.label} menu`} className="-mx-5 flex gap-2 overflow-x-auto px-5 py-1 sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0 [&>a]:shrink-0">
      {role.nav.map((n) => (
        <NavLink key={n.to + n.label} to={n.to} end={n.end} className={pill}>{n.label}</NavLink>
      ))}
    </nav>
  );
}

function OfflineBanner() {
  const [online, setOnline] = useState(() => (typeof navigator === "undefined" ? true : navigator.onLine));
  useEffect(() => {
    const up = () => setOnline(true), down = () => setOnline(false);
    window.addEventListener("online", up); window.addEventListener("offline", down);
    return () => { window.removeEventListener("online", up); window.removeEventListener("offline", down); };
  }, []);
  return (
    <div role="status" aria-live="polite">
      {!online && (
        <p className="bg-ink px-5 py-2 text-center text-sm text-cream-50">
          You're offline. What you see may be out of date, and changes can't be saved until you're back online.
        </p>
      )}
    </div>
  );
}

/** On every page change: set the tab title, scroll to the top and (if the user came from the menu) move focus to the page,
 *  so keyboard and screen-reader users start at the top of the new screen instead of being left on the old link. */
function usePageChange(headerRef) {
  const { pathname } = useLocation();
  const first = useRef(true);
  useEffect(() => {
    document.title = titleFor(pathname);
    if (first.current) { first.current = false; return; }
    window.scrollTo(0, 0);
    const active = document.activeElement;
    const fromMenu = !active || active === document.body || headerRef.current?.contains(active);
    if (fromMenu) document.getElementById("main")?.focus({ preventScroll: true });
  }, [pathname, headerRef]);
}

export default function AppShell() {
  const role = useRole();
  const { pathname } = useLocation();
  const headerRef = useRef(null);
  usePageChange(headerRef);
  // While a consumer is answering a test the menu and footer step aside, so nothing competes with the question
  const focusMode = /^\/consumer\/test\//.test(pathname);

  return (
    <>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-ink focus:px-5 focus:py-3 focus:text-cream-50"
      >
        Skip to content
      </a>
      <OfflineBanner />
      <header ref={headerRef} className="mx-auto max-w-6xl px-5 pb-1 pt-3 sm:pt-4">
        <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
          <Link to="/" className="inline-flex min-h-[44px] items-center font-display text-2xl font-semibold">Glow Lab</Link>
          <RoleSwitcher active={role} />
        </div>
        {role && !focusMode && <div className="mt-1"><RoleNav role={role} /></div>}
      </header>
      <main id="main" tabIndex={-1} className="mx-auto max-w-6xl px-5 pb-10 pt-5 outline-none">
        <ErrorBoundary key={pathname}>
          <Outlet />
        </ErrorBoundary>
      </main>
      {!focusMode && <footer className="mx-auto max-w-6xl px-5 pb-8 text-sm text-ink-soft">
        <p>
          Glow Lab is a prototype. Every consumer and review is fictional.{" "}
          <Link to="/design" className="inline-flex min-h-[44px] items-center font-medium text-ink underline underline-offset-4">Design system</Link>
        </p>
      </footer>}
    </>
  );
}
