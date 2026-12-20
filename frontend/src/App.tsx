import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { api } from "./api/client";
import { Navbar } from "./components/Navbar";
import { HomePage } from "./pages/HomePage";
import { ReportPage } from "./pages/ReportPage";

export function App() {
  const [geminiConfigured, setGeminiConfigured] = useState<boolean | null>(null);

  useEffect(() => {
    api
      .health()
      .then((res) => setGeminiConfigured(res.gemini_configured))
      .catch(() => setGeminiConfigured(null));
  }, []);

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
        <Navbar geminiConfigured={geminiConfigured} />
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/analysis/:id" element={<ReportPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
        <footer className="border-t border-slate-900 py-4 text-center text-xs text-slate-500">
          RepoMind AI &middot; FastAPI + Gemini Agents + Pylint &amp; Bandit + React
        </footer>
      </div>
    </BrowserRouter>
  );
}

export default App;
