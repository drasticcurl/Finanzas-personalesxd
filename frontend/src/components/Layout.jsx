import { NavLink } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'

const NAV = [
  { to: '/', label: 'Inicio', icon: '🏠', end: true },
  { to: '/movimientos', label: 'Movim.', icon: '💸' },
  { to: '/presupuestos', label: 'Presup.', icon: '📋' },
  { to: '/cuentas', label: 'Cuentas', icon: '🏦' },
  { to: '/deudas', label: 'Deudas', icon: '🤝' },
  { to: '/metas', label: 'Metas', icon: '🎯' },
]

const MORE = [
  { to: '/recurrentes', label: 'Recurrentes', icon: '🔁' },
  { to: '/categorias', label: 'Categorías', icon: '🏷️' },
]

export default function Layout({ children }) {
  const { userName, logoutUser } = useAuth()
  const { theme, toggle } = useTheme()

  return (
    <div className="app-shell">
      {/* Sidebar (desktop) */}
      <aside className="glass sidebar">
        <div className="brand">💠 Finanzas</div>
        {[...NAV, ...MORE].map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => (isActive ? 'active' : '')}>
            <span className="nav-ico">{n.icon}</span> {n.label}
          </NavLink>
        ))}
        <div style={{ flex: 1 }} />
        <button className="btn btn-sm" onClick={toggle}>
          {theme === 'dark' ? '☀️ Claro' : '🌙 Oscuro'}
        </button>
        <button className="btn btn-sm" onClick={logoutUser} style={{ marginTop: 6 }}>
          Cambiar usuario
        </button>
      </aside>

      <div className="main-col">
        {/* Topbar (móvil) */}
        <div className="glass topbar">
          <span className="brand">💠 Finanzas</span>
          <span className="spacer" />
          <span className="chip">{userName}</span>
          <button className="icon-btn" onClick={toggle} aria-label="Tema">
            {theme === 'dark' ? '☀️' : '🌙'}
          </button>
          <button className="icon-btn" onClick={logoutUser} aria-label="Cambiar usuario">
            ⇄
          </button>
        </div>

        <main className="content">{children}</main>
      </div>

      {/* Bottom nav (móvil) */}
      <nav className="glass bottom-nav">
        {NAV.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => (isActive ? 'active' : '')}>
            <span className="nav-ico">{n.icon}</span>
            {n.label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
