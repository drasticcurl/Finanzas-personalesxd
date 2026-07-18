import { useMemo, useState } from 'react'
import {
  useTransactions,
  useTransactionMutations,
  useAccounts,
  useCategories,
} from '../api/hooks'
import { Card, Modal, Field, Spinner, Empty } from '../components/ui'
import { fmtEur, fmtDate, todayISO, TX_TYPE_LABELS } from '../utils/format'

function CategorySelect({ categories, type, value, onChange }) {
  // Aplana categorías grandes + subcategorías del tipo dado.
  const options = []
  ;(categories || [])
    .filter((c) => c.type === type)
    .forEach((c) => {
      options.push({ id: c.id, label: c.name })
      ;(c.children || []).forEach((ch) => options.push({ id: ch.id, label: `\u00A0\u00A0↳ ${ch.name}` }))
    })
  return (
    <select value={value || ''} onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
      <option value="">Sin categoría</option>
      {options.map((o) => (
        <option key={o.id} value={o.id}>
          {o.label}
        </option>
      ))}
    </select>
  )
}

const emptyForm = () => ({
  type: 'gasto',
  amount: '',
  account_id: '',
  dest_account_id: '',
  category_id: null,
  occurred_on: todayISO(),
  note: '',
})

export default function Movimientos() {
  const [filters, setFilters] = useState({ type: '', account_id: '' })
  const params = useMemo(() => {
    const p = {}
    if (filters.type) p.type = filters.type
    if (filters.account_id) p.account_id = Number(filters.account_id)
    return p
  }, [filters])

  const { data: txs, isLoading } = useTransactions(params)
  const { data: accounts } = useAccounts()
  const { data: categories } = useCategories()
  const { create, transfer, remove } = useTransactionMutations()

  const [open, setOpen] = useState(false)
  const [form, setForm] = useState(emptyForm())
  const [error, setError] = useState('')

  const accName = (id) => (accounts || []).find((a) => a.id === id)?.name || '—'

  const openNew = () => {
    setForm({ ...emptyForm(), account_id: accounts?.[0]?.id || '' })
    setError('')
    setOpen(true)
  }

  const save = async () => {
    setError('')
    const amount = parseFloat(form.amount)
    if (!amount || amount <= 0) return setError('Importe inválido')
    if (!form.account_id) return setError('Elegí una cuenta')
    try {
      if (form.type === 'transferencia') {
        if (!form.dest_account_id) return setError('Elegí la cuenta destino')
        if (form.dest_account_id === form.account_id) return setError('Origen y destino deben ser distintos')
        await transfer.mutateAsync({
          amount,
          account_id: Number(form.account_id),
          dest_account_id: Number(form.dest_account_id),
          occurred_on: form.occurred_on,
          note: form.note || null,
        })
      } else {
        await create.mutateAsync({
          type: form.type,
          amount,
          account_id: Number(form.account_id),
          category_id: form.category_id,
          occurred_on: form.occurred_on,
          note: form.note || null,
        })
      }
      setOpen(false)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error al guardar')
    }
  }

  const del = async (t) => {
    if (window.confirm('¿Eliminar este movimiento?')) await remove.mutateAsync(t.id)
  }

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-head">
        <h1>Movimientos</h1>
        <button className="btn btn-primary" onClick={openNew}>
          + Nuevo
        </button>
      </div>

      {/* Filtros */}
      <Card>
        <div className="grid grid-2">
          <Field label="Tipo">
            <select value={filters.type} onChange={(e) => setFilters({ ...filters, type: e.target.value })}>
              <option value="">Todos</option>
              <option value="gasto">Gasto</option>
              <option value="ingreso">Ingreso</option>
              <option value="transferencia">Transferencia</option>
            </select>
          </Field>
          <Field label="Cuenta">
            <select value={filters.account_id} onChange={(e) => setFilters({ ...filters, account_id: e.target.value })}>
              <option value="">Todas</option>
              {(accounts || []).map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
          </Field>
        </div>
      </Card>

      {isLoading ? (
        <Spinner />
      ) : !txs || txs.length === 0 ? (
        <Empty>No hay movimientos</Empty>
      ) : (
        <Card>
          <div className="list">
            {txs.map((t) => (
              <div className="list-row" key={t.id}>
                <div className="grow">
                  <div>
                    {TX_TYPE_LABELS[t.type]}
                    {t.type === 'transferencia' && (
                      <span className="muted">
                        {' '}
                        · {accName(t.account_id)} → {accName(t.dest_account_id)}
                      </span>
                    )}
                    {t.type !== 'transferencia' && <span className="muted"> · {accName(t.account_id)}</span>}
                  </div>
                  <div className="muted">
                    {fmtDate(t.occurred_on)} {t.note ? `· ${t.note}` : ''}
                  </div>
                </div>
                <div className={t.type === 'ingreso' ? 'amount-pos' : t.type === 'gasto' ? 'amount-neg' : 'amount-neutral'}>
                  {t.type === 'gasto' ? '-' : t.type === 'ingreso' ? '+' : ''}
                  {fmtEur(t.amount)}
                </div>
                <button className="icon-btn" onClick={() => del(t)}>
                  🗑️
                </button>
              </div>
            ))}
          </div>
        </Card>
      )}

      {open && (
        <Modal title="Nuevo movimiento" onClose={() => setOpen(false)}>
          <Field label="Tipo">
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value, category_id: null })}>
              <option value="gasto">Gasto</option>
              <option value="ingreso">Ingreso</option>
              <option value="transferencia">Transferencia</option>
            </select>
          </Field>
          <Field label="Importe (€)">
            <input type="number" step="0.01" value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
          </Field>
          <Field label={form.type === 'transferencia' ? 'Cuenta origen' : 'Cuenta'}>
            <select value={form.account_id} onChange={(e) => setForm({ ...form, account_id: Number(e.target.value) })}>
              <option value="">Elegir…</option>
              {(accounts || []).map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
          </Field>

          {form.type === 'transferencia' ? (
            <Field label="Cuenta destino">
              <select value={form.dest_account_id} onChange={(e) => setForm({ ...form, dest_account_id: Number(e.target.value) })}>
                <option value="">Elegir…</option>
                {(accounts || []).map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </select>
            </Field>
          ) : (
            <Field label="Categoría">
              <CategorySelect
                categories={categories}
                type={form.type}
                value={form.category_id}
                onChange={(v) => setForm({ ...form, category_id: v })}
              />
            </Field>
          )}

          <Field label="Fecha">
            <input type="date" value={form.occurred_on} onChange={(e) => setForm({ ...form, occurred_on: e.target.value })} />
          </Field>
          <Field label="Nota (opcional)">
            <input value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} />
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
