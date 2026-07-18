// Componentes de UI reutilizables (sistema glass).
import { useEffect } from 'react'

export function Card({ title, children, className = '', ...rest }) {
  return (
    <div className={`glass card ${className}`} {...rest}>
      {title && <div className="card-title">{title}</div>}
      {children}
    </div>
  )
}

export function Modal({ title, onClose, children }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="glass modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3 style={{ margin: 0 }}>{title}</h3>
          <button className="icon-btn" onClick={onClose} aria-label="Cerrar">
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  )
}

export function Progress({ percent }) {
  const p = Math.min(100, Math.max(0, percent || 0))
  const cls = p >= 100 ? 'danger' : p >= 80 ? 'warn' : ''
  return (
    <div className={`progress ${cls}`}>
      <span style={{ width: `${p}%` }} />
    </div>
  )
}

export function Spinner() {
  return <div className="spinner" />
}

export function Empty({ children }) {
  return <div className="empty">{children}</div>
}

export function Field({ label, children }) {
  return (
    <div className="field">
      {label && <label>{label}</label>}
      {children}
    </div>
  )
}

export function Chip({ children }) {
  return <span className="chip">{children}</span>
}
