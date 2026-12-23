import { Outlet } from "react-router-dom";

/** Insights Specialist area. The menu (Dashboard, Studies, New study, Glow AI) is the shared role bar in the app shell. */
export default function InsightsLayout() {
  return (
    <div className="mx-auto max-w-6xl">
      <Outlet />
    </div>
  );
}
