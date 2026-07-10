import { HashRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Dashboard } from './app/Dashboard'
import { OverviewTab } from './app/tabs/OverviewTab'
import { GraphExplorerTab } from './app/tabs/GraphExplorerTab'
import { StudioTab } from './app/tabs/StudioTab'
import { ProjectsTab } from './app/tabs/ProjectsTab'
import { ConnectorsTab } from './app/tabs/ConnectorsTab'
import { ContextOpsTab } from './app/tabs/ContextOpsTab'
import { AtlasTab } from './app/tabs/AtlasTab'
import { TrustTab } from './app/tabs/TrustTab'
import { McpTab } from './app/tabs/McpTab'
import { TalkTab } from './app/tabs/TalkTab'
import { LedgerTab } from './app/tabs/LedgerTab'

export function App() {
  return (
    <HashRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/app/overview" replace />} />
        <Route path="/app" element={<Dashboard />}>
          <Route index element={<Navigate to="overview" replace />} />
          <Route path="overview" element={<OverviewTab />} />
          <Route path="graph" element={<GraphExplorerTab />} />
          <Route path="studio" element={<StudioTab />} />
          <Route path="context-ops" element={<ContextOpsTab />} />
          <Route path="atlas" element={<AtlasTab />} />
          <Route path="trust" element={<TrustTab />} />
          <Route path="mcp" element={<McpTab />} />
          <Route path="connectors" element={<ConnectorsTab />} />
          <Route path="projects" element={<ProjectsTab />} />
          <Route path="talk" element={<TalkTab />} />
          <Route path="ledger" element={<LedgerTab />} />
          <Route path="*" element={<Navigate to="overview" replace />} />
        </Route>
        <Route path="*" element={<Navigate to="/app/overview" replace />} />
      </Routes>
    </HashRouter>
  )
}
