import { useState } from 'react'
import { useAccounts, useAccountMutations } from '../api/hooks'
import { Card, Modal, Field, Spinner, Empty, Chip } from '../components/ui'
import { fmtEur, ACCOUNT_TYPE_LABELS, OWNER_LABELS } from '../utils/format'

const TYPES = Object.keys(ACCOUNT_TYPE_LABELS)
const OWNERS = Object.keys(OWNER_LABELS)

const EMPTY = { name: '', type: 'efectivo', owner_label: 'compartida', initial_balance: '0' }

export default function Cuentas() {
  const { data: accounts, isLoading } = useAccounts()
  const { create, update, remove } = useAccountMutations()
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState('')

  const openNew = () => {
    setEditing(null)
    setForm(EMPTY)
    setError('')
    setOpen(true)
  }
  const openEdit = (a) => {
    setEditing(a)
    setForm({ name: a.name, type: a.type, owner_label: a.owner_label, initial_balance: a.initial_balance })
    setError('')
    setOpen(true)
  }

  const save = async () => {
    setError('')
    if (!form.name.trim()) return setError('El nombre es obligatorio')
    const payload = { ...form, initial_balance: form.initial_balance || '0' }
    try {
      if (editing) await update.mutateAsync({ id: editing.id, ...payload })
      else await create.mutateAsync(payload)
      setOpen(false)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error al guardar')
    }
  }

  const del = async (a) => {
    if (window.confirm(`¿Archivar la cuenta "${a.name}"?`)) await remove.mutateAsync(a.id)
  }

  if (isLoading) return <Spinner />

  const total = (accounts || []).reduce((s, a) => s + parseFloat(a.balance || 0), 0)

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-head">
        <h1>Cuentas</h1>
        <button className="btn btn-primary" onClick={openNew}>
          + Nueva
        </button>
      </div>

      <Card title="Saldo total">
        <div className="stat-value">{fmtEur(total)}</div>
      </Card>

      {(!accounts || accounts.length === 0) && <Empty>No hay cuentas todavía</Empty>}

      <div className="grid grid-auto">
        {(accounts || []).map((a) => (
          <Card key={a.id}>
            <div className="section-head" style={{ margin: 0 }}>
              <strong>{a.name}</strong>
              <div>
                <button className="icon-btn" onClick={() => openEdit(a)}>✏️</button>
                <button className="icon-btn" onClick={() => del(a)}>🗑️</button>
              </div>
            </div>
            <div className="stat-value" style={{ fontSize: '1.3rem', margin: '6px 0' }}>
              {fmtEur(a.balance)}
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <Chip>{ACCOUNT_TYPE_LABELS[a.type]}</Chip>
              <Chip>{OWNER_LABELS[a.owner_label]}</Chip>
            </div>
          </Card>
        ))}
      </div>

      {open && (
        <Modal title={editing ? 'Editar cuenta' : 'Nueva cuenta'} onClose={() => setOpen(false)}>
          <Field label="Nombre">
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Ej. Efectivo, Banco..." />
          </Field>
          <Field label="Tipo">
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
              {TYPES.map((t) => (
                <option key={t} value={t}>
                  {ACCOUNT_TYPE_LABELS[t]}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Dueño (etiqueta)">
            <select value={form.owner_label} onChange={(e) => setForm({ ...form, owner_label: e.target.value })}>
              {OWNERS.map((o) => (
                <option key={o} value={o}>
                  {OWNER_LABELS[o]}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Saldo inicial (€)">
            <input
              type="number"
              step="0.01"
              value={form.initial_balance}
              onChange={(e) => setForm({ ...form, initial_balance: e.target.value })}
            />
          </Field>
          <div className="error-text">{error}</div>
          <button className="btn btn-primary btn-block" onClick={save}>
            Guardar
          </button>
        </Modal>
      )}
    </div>
  )
}
