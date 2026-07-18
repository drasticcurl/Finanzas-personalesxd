import { useState } from 'react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function PinScreen() {
  const { savePinToken } = useAuth()
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')

  const submit = async (value) => {
    setError('')
    try {
      const r = await api.post('/auth/pin', { pin: value })
      savePinToken(r.data.token)
    } catch (e) {
      setError('PIN incorrecto')
      setPin('')
    }
  }

  const press = (d) => {
    if (pin.length >= 4) return
    const next = pin + d
    setPin(next)
    if (next.length === 4) submit(next)
  }

  const back = () => setPin((p) => p.slice(0, -1))

  return (
    <div className="center-screen">
      <div className="glass auth-card">
        <div style={{ fontSize: '2.4rem' }}>💠</div>
        <h2>Finanzas del Hogar</h2>
        <p className="muted">Ingresá el PIN de acceso</p>

        <div className="pin-dots">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className={`pin-dot ${i < pin.length ? 'filled' : ''}`} />
          ))}
        </div>
        <div className="error-text">{error}</div>

        <div className="keypad">
          {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
            <button key={n} className="btn key" onClick={() => press(String(n))}>
              {n}
            </button>
          ))}
          <button className="btn key" onClick={back} aria-label="Borrar">
            ⌫
          </button>
          <button className="btn key" onClick={() => press('0')}>
            0
          </button>
          <span />
        </div>
      </div>
    </div>
  )
}
