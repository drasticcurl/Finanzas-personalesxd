import { useState } from 'react'
import { useGoals, useGoalMutations } from '../api/hooks'
import { Card, Modal, Field, Spinner, Empty, Progress, Chip } from '../components/ui'
import { fmtEur, fmtDate, todayISO } from '../utils/format'

export default function Metas() {
  const { data: goals, isLoading } = useGoals()
  const { create, remove, contribute, uncontribute } = useGoalMutations()

  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ name: '', target_amount: '', deadline: '' })
  const [error, setError] = useState('')

  const [contribOpen, setContribOpen] = useState(null)
  const [contribForm, setContribForm] = useState({ amount: '', contributed_on: todayISO() })
  const [contribError, setContribError] = useState('')

  const openNew = () => {
    setForm({ name: '', target_amount: '', deadline: '' })
    setError('')
    setOpen(true)
  }

  const save = async () => {
    setError('')
    const target = parseFloat(form.target_amount)
    if (!form.name.trim()) return setError('El nombre es obligatorio')
    if (!target || target <= 0) return setError('Objetivo inválido')
    try {
      await create.mutateAsync({ name: form.name, target_amount: target, deadline: form.deadline || null })
      setOpen(false)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error al guardar')
    }
  }

  const openContrib = (g) => {
    setContribOpen(g)
    setContribForm({ amount: '', contributed_on: todayISO() })
    setContribError('')
  }

  const submitContrib = async () => {
    setContribError('')
    const amount = parseFloat(contribForm.amount)
    if (!amount || amount <= 0) return setContribError('Importe inválido')
    try {
      await contribute.mutateAsync({ id: contribOpen.id, amount, contributed_on: contribForm.contributed_on })
      setContribOpen(null)
    } catch (e) {
      setContribError(e?.response?.data?.detail || 'Error al aportar')
    }
  }

  const del = async (g) => {
    if (window.confirm(`¿Eliminar la meta "${g.name}"?`)) await remove.mutateAsync(g.id)
  }
  const delContrib = async (g, c) => {
    if (window.confirm('¿Eliminar este aporte?')) await uncontribute.mutateAsync({ id: g.id, contributionId: c.id })
  }

  if (isLoading) return <Spinner />

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-head">
        <h1>Metas de ahorro</h1>
        <button className="btn btn-primary" onClick={openNew}>
          + Nueva
        </button>
      </div>

      {(!goals || goals.length === 0) && <Empty>No hay metas todavía</Empty>}

      <div className="grid grid-auto">
        {(goals || []).map((g) => (
          <Card key={g.id}>
            <div className="section-head" style={{ margin: 0 }}>
              <strong>{g.name}</strong>
              <div>
                <button className="icon-btn" onClick={() => del(g)}>🗑️</button>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '4px 0 8px' }}>
              {g.status === 'completada' && <Chip>✅ Completada</Chip>}
              {g.deadline && <Chip>Fecha límite {fmtDate(g.deadline)}</Chip>}
            </div>
            <div className="muted">
              {fmtEur(g.accumulated)} de {fmtEur(g.target_amount)} · {g.percent.toFixed(0)}%
            </div>
            <Progress percent={g.percent} />
            <div className="muted" style={{ marginTop: 6 }}>
              Falta {fmtEur(g.remaining)}
            </div>
            <button className="btn btn-sm btn-primary btn-block" style={{ marginTop: 10 }} onClick={() => openContrib(g)}>
              + Aporte
            </button>
            {g.contributions?.length > 0 && (
              <div className="list" style={{ marginTop: 8 }}>
                {g.contributions.map((c) => (
                  <div className="list-row" key={c.id}>
                    <div className="grow muted">{fmtDate(c.contributed_on)}</div>
                    <div className="amount-pos">{fmtEur(c.amount)}</div>
                    <button className="icon-btn" onClick={() => delContrib(g, c)}>
                      🗑️
                    </button>
                  </div>
                ))}
              </div>
            )}
          </Card>
        ))}
      </div>

      {open && (
        <Modal title="Nueva meta" onClose={() => setOpen(false)}>
          <Field label="Nombre">
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Ej. Viaje, Fondo emergencia…" />
          </Field>
          <Field label="Objetivo (€)">
            <input type="number" step="0.01" value={form.target_amount} onChange={(e) => setForm({ ...form, target_amount: e.target.value })} />
          </Field>
          <Field label="Fecha límite (opcional)">
            <input type="date" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} />
          </Field>
          <div className="error-text">{error}</div>
          <button className="btn btn-primary btn-block" onClick={save}>
            Guardar
          </button>
        </Modal>
      )}

      {contribOpen && (
        <Modal title={`Aporte — ${contribOpen.name}`} onClose={() => setContribOpen(null)}>
          <Field label="Importe (€)">
            <input type="number" step="0.01" value={contribForm.amount} onChange={(e) => setContribForm({ ...contribForm, amount: e.target.value })} />
          </Field>
          <Field label="Fecha">
            <input type="date" value={contribForm.contributed_on} onChange={(e) => setContribForm({ ...contribForm, contributed_on: e.target.value })} />
          </Field>
          <div className="error-text">{contribError}</div>
          <button className="btn btn-primary btn-block" onClick={submitContrib}>
            Aportar
          </button>
        </Modal>
      )}
    </div>
  )
}
