import type { ReactNode } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { Spinner } from './components/ui';
import { DashboardProvider } from './dashboard/DashboardContext';
import { DashboardPage } from './dashboard/DashboardPage';
import { Landing } from './pages/Landing';
import { Login } from './pages/Login';
import { OnboardingTemplate } from './pages/OnboardingTemplate';
import { OnboardingWhatsApp } from './pages/OnboardingWhatsApp';
import { Signup } from './pages/Signup';
import { SessionProvider, useSession } from './session';

export function App() {
  return (
    <SessionProvider>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/signup" element={<Signup />} />
        <Route path="/login" element={<Login />} />
        <Route
          path="/onboarding/whatsapp"
          element={
            <RequireSession>
              <OnboardingWhatsApp />
            </RequireSession>
          }
        />
        <Route
          path="/onboarding/template"
          element={
            <RequireSession>
              <OnboardingTemplate />
            </RequireSession>
          }
        />
        <Route
          path="/app"
          element={
            <RequireWorkspace>
              <DashboardProvider>
                <DashboardPage />
              </DashboardProvider>
            </RequireWorkspace>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </SessionProvider>
  );
}

function RequireSession({ children }: { children: ReactNode }) {
  const { session, checked } = useSession();
  if (!checked) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Spinner label="Checking your session" />
      </div>
    );
  }
  if (!session) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

function RequireWorkspace({ children }: { children: ReactNode }) {
  const { session, checked } = useSession();
  if (!checked) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Spinner label="Checking your workspace" />
      </div>
    );
  }
  if (!session) {
    return <Navigate to="/login" replace />;
  }
  if (session.business.template_key === null) {
    return <Navigate to="/onboarding/template" replace />;
  }
  return <>{children}</>;
}
