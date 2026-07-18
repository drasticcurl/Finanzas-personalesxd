import { useState } from 'react'
import { useRecurring, useRecurringMutations, useAccounts, useCategories } from '../api/hooks'
import { Card, Modal, Field, Spinner, Empty, Chip } from '../components/ui'
import { fmtEur } from '../utils/format'

const emptyForm = () => ({
  name: '',
  type: 'gasto',
  amount: '',
  account_id: '',
  category_id: '',
  day_of_month: 1,
})

export default function Recurrentes() {
  const { data: items, isLoading } = useRecurring()
  const { data: accounts } = useAccounts()
  const { data: categories } = useCategories()
  const { create, update, remove } = useRecurringMutations()

  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(emptyForm())
  const [error, setError] = useState('')

  const catOptions = (type) => {
    const out = []
    ;(categories || [])
      .filter((c) => c.type === type)
      .forEach((c) => {
        out.push({ id: c.id, label: c.name })
        ;(c.children || []).forEach((ch) => out.push({ id: ch.id, label: `↳ ${ch.name}` }))
      })
    return out
  }

  const accName = (id) => (accounts || []).find((a) => a.id === id)?.name || '—'

  const openNew = () => {
    setEditing(null)
    setForm({ ...emptyForm(), account_id: accounts?.[0]?.id || '' })
    setError('')
    setOpen(true)
  }
  const openEdit = (r) => {
    setEditing(r)
    setForm({ name: r.name, type: r.type, amount: r.amount, account_id: r.account_id, category_id: r.category_id, day_of_month: r.day_of_month })
    setError('')
    setOpen(true)
  }

  const save = async () => {
    setError('')
    const amount = parseFloat(form.amount)
    if (!form.name.trim()) return setError('El nombre es obligatorio')
    if (!amount || amount <= 0) return setError('Importe inválido')
    if (!form.account_id) return setError('Elegí una cuenta')
    if (!form.category_id) return setError('Elegí una categoría')
    const payload = {
      name: form.name,
      type: form.type,
      amount,
      account_id: Number(form.account_id),
      category_id: Number(form.category_id),
      day_of_month: Number(form.day_of_month),
    }
    try {
      if (editing) await update.mutateAsync({ id: editing.id, ...payload })
      else await create.mutateAsync(payload)
      setOpen(false)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error al guardar')
    }
  }

  const del = async (r) => {
    if (window.confirm(`¿Eliminar el recurrente "${r.name}"?`)) await remove.mutateAsync(r.id)
  }

  if (isLoading) return <Spinner />

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-head">
        <h1>Gastos fijos / recurrentes</h1>
        <button className="btn btn-primary" onClick={openNew}>
          + Nuevo
        </button>
      </div>

      <Card>
        <p className="muted" style={{ margin: 0 }}>
          🔔 El bot avisa por Telegram el día del vencimiento y pide tu aprobación (Sí / No / Posponer).
          Nada se descuenta automáticamente.
        </p>
      </Card>

      {(!items || items.length === 0) && <Empty>No hay recurrentes definidos</Empty>}

      <div className="grid grid-auto">
        {(items || []).map((r) => (
          <Card key={r.id}>
            <div className="section-head" style={{ margin: 0 }}>
              <strong>{r.name}</strong>
              <div>
                <button className="icon-btn" onClick={() => openEdit(r)}>✏️</button>
                <button className="icon-btn" onClick={() => del(r)}>🗑️</button>
              </div>
            </div>
            <div className="stat-value" style={{ fontSize: '1.2rem', margin: '4px 0' }}>
              {fmtEur(r.amount)}
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <Chip>{r.type === 'gasto' ? 'Gasto' : 'Ingreso'}</Chip>
              <Chip>Día {r.day_of_month}</Chip>
              <Chip>{accName(r.account_id)}</Chip>
            </div>
          </Card>
        ))}
      </div>

      {open && (
        <Modal title={editing ? 'Editar recurrente' : 'Nuevo recurrente'} onClose={() => setOpen(false)}>
          <Field label="Nombre">
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Ej. Alquiler, Netflix…" />
          </Field>
          <Field label="Tipo">
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value, category_id: '' })}>
              <option value="gasto">Gasto</option>
              <option value="ingreso">Ingreso</option>
            </select>
          </Field>
          <Field label="Importe (€)">
            <input type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
          </Field>
          <Field label="Cuenta">
            <select value={form.account_id} onChange={(e) => setForm({ ...form, account_id: Number(e.target.value) })}>
              <option value="">Elegir…</option>
              {(accounts || []).map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Categoría">
            <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: Number(e.target.value) })}>
              <option value="">Elegir…</option>
              {catOptions(form.type).map((o) => (
                <option key={o.id} value={o.id}>
                  {o.label}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Día del mes (1-31)">
            <input
              type="number"
              min="1"
              max="31"
              value={form.day_of_month}
              onChange={(e) => setForm({ ...form, day_of_month: e.target.value })}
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
