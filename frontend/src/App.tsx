import { useDashboardData } from './hooks/useDashboardData';
import { DashboardProvider } from './context/DashboardContext';
import type { DashboardData } from './context/DashboardContext';
import ErrorBoundary from './components/ErrorBoundary';
import DashboardShell from './components/DashboardShell';
import { textPrimary, textMuted } from './tokens';

export default function App() {
  const { isLoading, data, error, refetch } = useDashboardData({ path: '/dashboard-data.json' });

  if (isLoading && !data) {
    return (
      <div style={{ color: textMuted, padding: '2rem' }}>
        Loading dashboard data…
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ color: textPrimary, padding: '2rem' }}>
        <p>Failed to load dashboard data: {error.message}</p>
        <button onClick={refetch}>Retry</button>
      </div>
    );
  }

  return (
    <DashboardProvider data={data as DashboardData} initialZoomLevel="Month">
      <ErrorBoundary>
        <DashboardShell />
      </ErrorBoundary>
    </DashboardProvider>
  );
}
