import { useEffect } from 'react'
import { HashRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from './shell/AppShell'
import { Landing } from './pages/public/Landing'
import { SignIn } from './pages/public/SignIn'
import {
  AccessDenied,
  Degraded,
  NotFound,
  QuotaExceeded,
} from './pages/states/PlatformStates'
import { Dashboard } from './pages/areas/Dashboard'
import { MyWork } from './pages/areas/MyWork'
import { Operations } from './pages/areas/Operations'
import { Observability } from './pages/areas/Observability'
import { Governance } from './pages/areas/Governance'
import { Administration } from './pages/areas/Administration'
import { Copilot } from './pages/areas/Copilot'
import { LakePortfolio } from './pages/lake/LakePortfolio'
import { LakeCockpit } from './pages/lake/LakeCockpit'
import { TabOverview } from './pages/lake/TabOverview'
import { TabCompose } from './pages/lake/TabCompose'
import TabOntology from './pages/lake/TabOntology'
import TabRules from './pages/lake/TabRules'
import TabKnowledge from './pages/lake/TabKnowledge'
import TabLineage from './pages/lake/TabLineage'
import { TabGraph } from './pages/lake/TabGraph'
import { TabAtlas } from './pages/lake/TabAtlas'
import { TabPulse } from './pages/lake/TabPulse'
import { TabRelease } from './pages/lake/TabRelease'
import { TabPlayground } from './pages/lake/TabPlayground'
import { TabSettings } from './pages/lake/TabSettings'
import { TabProducts } from './pages/lake/TabProducts'
import { TabGovern } from './pages/lake/TabGovern'
import { ProductCockpit } from './pages/product/ProductCockpit'
import { ProductOverview } from './pages/product/ProductOverview'
import { ProductOntology } from './pages/product/ProductOntology'
import { ProductMethods } from './pages/product/ProductMethods'
import { ProductAtlas } from './pages/product/ProductAtlas'
import { ProductGraph } from './pages/product/ProductGraph'
import { ProductRelease } from './pages/product/ProductRelease'
import { ProductPlaygroundTab } from './pages/product/ProductPlaygroundTab'
import { ProductSettings } from './pages/product/ProductSettings'
import { Connections } from './pages/catalogue/Connections'
import { ConnectionWizard } from './pages/catalogue/ConnectionWizard'
import { ConnectionDetail } from './pages/catalogue/ConnectionDetail'
import { Models } from './pages/catalogue/Models'
import { CatalogueHub } from './pages/catalogue/CatalogueHub'
import { McpServers } from './pages/catalogue/McpServers'
import { Consumers } from './pages/catalogue/Consumers'
import { ReferenceTools } from './pages/catalogue/ReferenceTools'
import { Skills } from './pages/catalogue/Skills'
import { TypeRegistry } from './pages/catalogue/TypeRegistry'
import { Exchange } from './pages/catalogue/Exchange'
import { useSession } from './lib/session'

/**
 * Routing mirrors the navigation model: a public face, then the authenticated
 * shell holding the **nine** sections, and inside Lakes the object-first
 * cockpit whose tabs are lenses on one lake rather than separate destinations.
 *
 * Every detail view is a route with a URL — dialogs are for confirmations only.
 * An engineer must be able to send a colleague a link to a failing run at 3am.
 */
export function App() {
  const bootstrap = useSession((s) => s.bootstrap)

  // Resolve the acting identity once, before any guarded route renders.
  useEffect(() => {
    void bootstrap()
  }, [bootstrap])

  return (
    <HashRouter>
      <Routes>
        {/* Public */}
        <Route path="/" element={<Landing />} />
        <Route path="/signin" element={<SignIn />} />

        {/* Authenticated shell */}
        <Route element={<AppShell />}>
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="work" element={<MyWork />} />

          <Route path="lakes" element={<LakePortfolio />} />
          <Route path="lakes/:lakeId" element={<LakeCockpit />}>
            <Route index element={<TabOverview />} />
            <Route path="compose" element={<TabCompose />} />
            <Route path="ontology" element={<TabOntology />} />
            <Route path="rules" element={<TabRules />} />
            <Route path="knowledge" element={<TabKnowledge />} />
            <Route path="graph" element={<TabGraph />} />
            <Route path="lineage" element={<TabLineage />} />
            <Route path="atlas" element={<TabAtlas />} />
            <Route path="products" element={<TabProducts />} />
            <Route path="release" element={<TabRelease />} />
            <Route path="pulse" element={<TabPulse />} />
            <Route path="playground" element={<TabPlayground />} />
            <Route path="govern" element={<TabGovern />} />
            <Route path="settings" element={<TabSettings />} />
          </Route>

          {/* The Context Product cockpit — a peer of the lake cockpit, not a
              tab inside it. A product is the thing that gets built, versioned
              and served, so it gets its own URL, its own object header and its
              own tab set. `/products/:id` is deliberately NOT nested under the
              lake path: a product is reachable directly from Operations, from
              a grant, from a ledger entry and from a shared link, and none of
              those callers should have to know the lake's id to construct it. */}
          <Route path="products/:productId" element={<ProductCockpit />}>
            <Route index element={<ProductOverview />} />
            {/* The same Compose component the lake mounts. One pipeline, two
                scopes — it reads `productId` from the outlet and writes that
                product's own layer instead of the shared one. */}
            <Route path="compose" element={<TabCompose />} />
            {/* Same story for both of these: the backend has taken product_id
                since the overlay landed, and the frontend never had a door to
                pass it from. TabRules is mounted verbatim — it reads lakeId and
                productId from the outlet, and the product cockpit provides
                both. */}
            <Route path="methods" element={<ProductMethods />} />
            <Route path="ontology" element={<ProductOntology />} />
            <Route path="rules" element={<TabRules />} />
            <Route path="atlas" element={<ProductAtlas />} />
            <Route path="graph" element={<ProductGraph />} />
            {/* Mounted verbatim from the lake. Each reads `lakeId` and
                `productId` from the outlet context, and the product cockpit
                supplies both — so the product sees its OWN layer rather than
                the lake's, without a second implementation to drift. */}
            <Route path="lineage" element={<TabLineage />} />
            <Route path="pulse" element={<TabPulse />} />
            <Route path="govern" element={<TabGovern />} />
            <Route path="interchange" element={<TabKnowledge />} />
            <Route path="release" element={<ProductRelease />} />
            <Route path="playground" element={<ProductPlaygroundTab />} />
            <Route path="settings" element={<ProductSettings />} />
          </Route>

          <Route path="operations" element={<Operations />} />
          {/* Merged by product decision: one section, two views inside it.
              The ledger and the traces stay distinct DATA — a governance number
              still never comes from a sampled span. */}
          <Route path="observability" element={<Observability />} />
          <Route path="observability/governance" element={<Governance />} />
          <Route path="governance" element={<Navigate to="/observability/governance" replace />} />
          {/* The Catalogue is a HUB with shelves, not one tabbed table. It
              previously linked nowhere, which left the connector catalogue and
              the model catalogue reachable only by typing their URLs — the
              product's whole approved supply chain, invisible. */}
          <Route path="catalogue" element={<CatalogueHub />} />
          <Route path="catalogue/connections" element={<Connections />} />
          {/* `new` is declared BEFORE `:connectionId` so it is never captured
              as an id. React Router ranks static segments above dynamic ones
              regardless of order, but the order says the intent out loud. */}
          <Route path="catalogue/connections/new" element={<ConnectionWizard />} />
          <Route path="catalogue/connections/:connectionId" element={<ConnectionDetail />} />
          <Route path="catalogue/models" element={<Models />} />
          {/* The estate of robots: who reads a product, and how to stop them. */}
          <Route path="catalogue/consumers" element={<Consumers />} />
          <Route path="catalogue/mcp" element={<McpServers />} />
          <Route path="catalogue/tools" element={<ReferenceTools />} />
          <Route path="catalogue/skills" element={<Skills />} />
          <Route path="catalogue/types" element={<TypeRegistry />} />
          <Route path="catalogue/exchange" element={<Exchange />} />
          <Route path="administration" element={<Administration />} />
          <Route path="copilot" element={<Copilot />} />

          {/* The four states a page can be in that are not "here is your data".
              Routed as well as rendered inline, so a redirect can land on one
              and so they can be linked to from an email or a ticket. */}
          <Route path="denied" element={<AccessDenied />} />
          <Route path="quota" element={<QuotaExceeded />} />
          <Route path="degraded" element={<Degraded />} />

          {/* A mistyped address is answered, not swallowed. This used to be
              `<Navigate to="/" />` at the top level, which dropped anyone with a
              stale or slightly wrong deep link onto the marketing page having
              destroyed the one piece of evidence — the URL — that would have
              explained it.

              It lives INSIDE the shell so the page keeps its navigation: the
              most useful thing to offer somebody who has landed nowhere is the
              way back. The shell is pathless, so this still matches every
              unmatched address, and an unauthenticated visitor is bounced to
              sign-in by the shell's own guard before it renders. */}
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </HashRouter>
  )
}
