import { HashRouter, Navigate, Route, Routes } from 'react-router-dom'
import type { ReactNode } from 'react'
import { Landing } from './pages/Landing'
import { Dashboard } from './app/Dashboard'
import { AnalyticsTab } from './app/tabs/AnalyticsTab'
import { GraphExplorerTab } from './app/tabs/GraphExplorerTab'
import { StudioTab } from './app/tabs/StudioTab'
import { ProjectsTab } from './app/tabs/ProjectsTab'
import { ConnectorsTab } from './app/tabs/ConnectorsTab'
import { ContextOpsTab } from './app/tabs/ContextOpsTab'
import { AtlasTab } from './app/tabs/AtlasTab'
import { McpTab } from './app/tabs/McpTab'
import { TalkTab } from './app/tabs/TalkTab'
import { LedgerTab } from './app/tabs/LedgerTab'
import { useSession } from './lib/session'

function RequireAuth({ children }: { children: ReactNode }) {
  const authed = useSession((s) => s.authed)
  return authed ? <>{children}</> : <Navigate to="/" replace />
}

export function App() {
  return (
    <HashRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/app" element={<RequireAuth><Dashboard /></RequireAuth>}>
          <Route index element={<Navigate to="analytics" replace />} />
          <Route path="analytics" element={<AnalyticsTab />} />
          {/* merged pages — keep old paths working */}
          <Route path="overview" element={<Navigate to="/app/analytics" replace />} />
          <Route path="trust" element={<Navigate to="/app/analytics" replace />} />
          <Route path="graph" element={<GraphExplorerTab />} />
          <Route path="studio" element={<StudioTab />} />
          <Route path="context-ops" element={<ContextOpsTab />} />
          <Route path="atlas" element={<AtlasTab />} />
          <Route path="mcp" element={<McpTab />} />
          <Route path="connectors" element={<ConnectorsTab />} />
          <Route path="projects" element={<ProjectsTab />} />
          <Route path="talk" element={<TalkTab />} />
          <Route path="ledger" element={<LedgerTab />} />
          <Route path="*" element={<Navigate to="analytics" replace />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </HashRouter>
  )
}
