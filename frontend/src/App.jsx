import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ThemeProvider } from "./components/ThemeContext";
import { ToastProvider } from "./components/ToastContext";

import LandingPage from "./pages/LandingPage";
import DashboardPage from "./pages/DashboardPage";
import UploadPage from "./pages/UploadPage";
import AnalyzerPage from "./pages/AnalyzerPage";
import AssistantPage from "./pages/AssistantPage";
import RecordsPage from "./pages/RecordsPage";
import TimelinePage from "./pages/TimelinePage";
import MultilingualPage from "./pages/MultilingualPage";
import ConsultationPage from "./pages/ConsultationPage";

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/upload" element={<UploadPage />} />
            <Route path="/analyzer" element={<AnalyzerPage />} />
            <Route path="/analyzer/:reportId" element={<AnalyzerPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
            <Route path="/records" element={<RecordsPage />} />
            <Route path="/timeline" element={<TimelinePage />} />
            <Route path="/multilingual" element={<MultilingualPage />} />
            <Route path="/consultation" element={<ConsultationPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </ThemeProvider>
  );
}
