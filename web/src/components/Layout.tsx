import { NavLink, Outlet } from 'react-router-dom'
import FireworksBadge from './FireworksBadge'
import ThemeToggle from './ThemeToggle'
import ErrorBoundary from './ErrorBoundary'

export default function Layout() {
  return (
    <div className="layout">
      <nav className="sidebar">
        <h1>
          🎆 Model <span>Discovery Lab</span>
        </h1>
        <NavLink to="/" end>
          Explore Models
        </NavLink>
        <NavLink to="/recipes">Recipes</NavLink>
        <NavLink to="/models">Model Catalog</NavLink>
        <NavLink to="/history">What We're Learning</NavLink>
        <NavLink to="/insights">Insights</NavLink>
        <div className="sidebar-section muted small">Advanced</div>
        <NavLink to="/compose">Quick Compare</NavLink>
        <NavLink to="/test-cases">Test Cases</NavLink>
        <div className="sidebar-footer">
          <ThemeToggle />
          <FireworksBadge />
        </div>
      </nav>
      <main className="content">
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </main>
    </div>
  )
}
