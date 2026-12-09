import { Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./components/Layout";
import { RequireAuth } from "./components/RequireAuth";
import Landing from "./pages/Landing";
import { ForgotPassword, Login, ResetPassword, Signup, VerifyEmail } from "./pages/AuthPages";
import { Disclaimer, Privacy } from "./pages/Legal";
import Onboarding from "./pages/Onboarding";
import Dashboard from "./pages/Dashboard";
import PlanPage from "./pages/PlanPage";
import Workouts from "./pages/Workouts";
import ProgressPage from "./pages/Progress";
import ProfilePage from "./pages/Profile";
import History from "./pages/History";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/signup" element={<Signup />} />
      <Route path="/login" element={<Login />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/verify-email" element={<VerifyEmail />} />
      <Route path="/privacy" element={<Privacy />} />
      <Route path="/disclaimer" element={<Disclaimer />} />

      <Route
        path="/onboarding"
        element={
          <RequireAuth>
            <Onboarding />
          </RequireAuth>
        }
      />
      <Route
        path="/app"
        element={
          <RequireAuth>
            <AppLayout />
          </RequireAuth>
        }
      >
        <Route index element={<Navigate to="/app/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="plan" element={<PlanPage />} />
        <Route path="workouts" element={<Workouts />} />
        <Route path="progress" element={<ProgressPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route path="history" element={<History />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
