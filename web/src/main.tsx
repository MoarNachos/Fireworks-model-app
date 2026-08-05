import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes, useParams } from 'react-router-dom'
import Layout from './components/Layout'
import ExplorePage from './pages/ExplorePage'
import ComposePage from './pages/ComposePage'
import ComparePage from './pages/ComparePage'
import HistoryPage from './pages/HistoryPage'
import ResultsPage from './pages/ResultsPage'
import TestCasesPage from './pages/TestCasesPage'
import ModelCatalogPage from './pages/ModelCatalogPage'
import RecipesPage from './pages/RecipesPage'
import { ThemeProvider } from './theme'
import './index.css'

/** Back-compat: /runs/:id → /compare/:id (params don't interpolate in Navigate). */
function RunRedirect() {
  const { runId } = useParams()
  return <Navigate to={`/compare/${runId}`} replace />
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
          <Route path="/" element={<ExplorePage />} />
          <Route path="/compare/:runId" element={<ComparePage />} />
          {/* back-compat: old detail links land on the new compare route */}
          <Route path="/runs/:runId" element={<RunRedirect />} />
          <Route path="/compose" element={<ComposePage />} />
          <Route path="/models" element={<ModelCatalogPage />} />
          <Route path="/recipes" element={<RecipesPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/insights" element={<ResultsPage />} />
          <Route path="/results" element={<Navigate to="/insights" replace />} />
          <Route path="/test-cases" element={<TestCasesPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  </React.StrictMode>,
)
