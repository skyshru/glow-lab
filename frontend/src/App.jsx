import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Backdrop } from "./components/ui";
import AppShell from "./components/layout/AppShell.jsx";
import Home from "./pages/Home.jsx";
import NotFound from "./pages/NotFound.jsx";
import Design from "./pages/Design.jsx";
import ConsumerSession from "./components/consumer/ConsumerSession.jsx";
import ConsumerHome from "./pages/consumer/ConsumerHome.jsx";
import Diary from "./pages/consumer/Diary.jsx";
import TestFlow from "./pages/consumer/TestFlow.jsx";
import Dashboard from "./pages/insights/Dashboard.jsx";
import InsightsLayout from "./pages/insights/InsightsLayout.jsx";
import StudiesList from "./pages/insights/StudiesList.jsx";
import StudyBuilder from "./pages/insights/StudyBuilder.jsx";
import AiLayout from "./pages/ai/AiLayout.jsx";
import Themes from "./pages/ai/Themes.jsx";
import Formula from "./pages/ai/Formula.jsx";
import Ask from "./pages/ai/Ask.jsx";
import Board from "./pages/scientist/Board.jsx";
import Brief from "./pages/scientist/Brief.jsx";

export default function App() {
  return (
    <BrowserRouter>
      <Backdrop />
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/" element={<Home />} />
          <Route path="/design" element={<Design />} />
          <Route path="/insights" element={<InsightsLayout />}>
            <Route index element={<Dashboard />} />
            <Route path="studies" element={<StudiesList />} />
            <Route path="studies/new" element={<StudyBuilder />} />
            <Route path="studies/:id/edit" element={<StudyBuilder />} />
          </Route>
          <Route path="/scientist">
            <Route index element={<Board />} />
            <Route path="brief" element={<Brief />} />
            <Route path="brief/:productId" element={<Brief />} />
          </Route>
          <Route path="/ai" element={<AiLayout />}>
            <Route index element={<Themes />} />
            <Route path="formula" element={<Formula />} />
            <Route path="ask" element={<Ask />} />
          </Route>
          <Route path="/consumer" element={<ConsumerSession />}>
            <Route index element={<ConsumerHome />} />
            <Route path="test/:participationId" element={<TestFlow />} />
            <Route path="diary" element={<Diary />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
