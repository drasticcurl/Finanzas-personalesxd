import { useState } from 'react'
import { useBudgets, useBudgetMutations, useCategories, useUsers } from '../api/hooks'
import { Card, Modal, Field, Spinner, Empty, Progress, Chip } from '../components/ui'
import { fmtEur } from '../utils/format'

export default function Presupuestos() {
  const { data: budgets, isLoading } = useBudgets()
  const { data: categories } = useCategories()
  const { data: users } = useUsers()
  const { create, update, remove } = useBudgetMutations()

  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState({ category_id: '', limit_amount: '', assignee_user_ids: [] })
  const [error, setError] = useState('')

  // Categorías grandes de gasto que no tienen presupuesto todavía (al crear).
  const bigExpense = (categories || []).filter((c) => c.type === 'gasto')

  const openNew = () => {
    setEditing(null)
    setForm({ category_id: '', limit_amount: '', assignee_user_ids: (users || []).map((u) => u.id) })
    setError('')
    setOpen(true)
  }
  const openEdit = (b) => {
    setEditing(b)
    setForm({ category_id: b.category_id, limit_amount: b.limit_amount, assignee_user_ids: b.assignee_user_ids })
    setError('')
    setOpen(true)
  }

  const toggleAssignee = (id) => {
    setForm((f) => ({
      ...f,
      assignee_user_ids: f.assignee_user_ids.includes(id)
        ? f.assignee_user_ids.filter((x) => x !== id)
        : [...f.assignee_user_ids, id],
    }))
  }

  const save = async () => {
    setError('')
    const limit = parseFloat(form.limit_amount)
    if (!limit || limit <= 0) return setError('Límite inválido')
    try {
      if (editing) {
        await update.mutateAsync({ id: editing.id, limit_amount: limit, assignee_user_ids: form.assignee_user_ids })
      } else {
        if (!form.category_id) return setError('Elegí una categoría')
        await create.mutateAsync({
          category_id: Number(form.category_id),
          limit_amount: limit,
          assignee_user_ids: form.assignee_user_ids,
        })
      }
      setOpen(false)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error al guardar')
    }
  }

  const del = async (b) => {
    if (window.confirm(`¿Eliminar el presupuesto de "${b.category_name}"?`)) await remove.mutateAsync(b.id)
  }

  const userName = (id) => (users || []).find((u) => u.id === id)?.display_name || ''

  if (isLoading) return <Spinner />

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-head">
        <h1>Presupuestos</h1>
        <button className="btn btn-primary" onClick={openNew}>
          + Nuevo
        </button>
      </div>

      {(!budgets || budgets.length === 0) && <Empty>No hay presupuestos definidos</Empty>}

      <div className="grid grid-auto">
        {(budgets || []).map((b) => (
          <Card key={b.id}>
            <div className="section-head" style={{ margin: 0 }}>
              <strong>{b.category_name}</strong>
              <div>
                <button className="icon-btn" onClick={() => openEdit(b)}>✏️</button>
                <button className="icon-btn" onClick={() => del(b)}>🗑️</button>
              </div>
            </div>
            <div className="muted" style={{ margin: '6px 0' }}>
              {fmtEur(b.spent)} de {fmtEur(b.limit_amount)} · {b.percent.toFixed(0)}%
            </div>
            <Progress percent={b.percent} />
            <div style={{ marginTop: 8 }} className={parseFloat(b.remaining) < 0 ? 'amount-neg' : 'muted'}>
              {parseFloat(b.remaining) < 0 ? `Excedido ${fmtEur(Math.abs(b.remaining))}` : `Queda ${fmtEur(b.remaining)}`}
            </div>
            <div style={{ display: 'flex', gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
              {b.assignee_user_ids.map((id) => (
                <Chip key={id}>🔔 {userName(id)}</Chip>
              ))}
            </div>
          </Card>
        ))}
      </div>

      {open && (
        <Modal title={editing ? 'Editar presupuesto' : 'Nuevo presupuesto'} onClose={() => setOpen(false)}>
          {!editing && (
            <Field label="Categoría (grande, gasto)">
              <select value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                <option value="">Elegir…</option>
                {bigExpense.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </Field>
          )}
          <Field label="Límite mensual (€)">
            <input type="number" step="0.01" value={form.limit_amount} onChange={(e) => setForm({ ...form, limit_amount: e.target.value })} />
          </Field>
          <Field label="Avisar por Telegram a">
            <div style={{ display: 'flex', gap: 8 }}>
              {(users || []).map((u) => (
                <button
                  key={u.id}
                  className={`btn btn-sm ${form.assignee_user_ids.includes(u.id) ? 'btn-primary' : ''}`}
                  onClick={() => toggleAssignee(u.id)}
                  type="button"
                >
                  {form.assignee_user_ids.includes(u.id) ? '✓ ' : ''}
                  {u.display_name}
                </button>
              ))}
            </div>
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
