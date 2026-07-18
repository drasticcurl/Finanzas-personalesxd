import { useState } from 'react'
import { useDebts, useDebtMutations, useAccounts } from '../api/hooks'
import { Card, Modal, Field, Spinner, Empty, Progress, Chip } from '../components/ui'
import { fmtEur, fmtDate, todayISO } from '../utils/format'

const DEBT_LABELS = { me_deben: 'Me deben', yo_debo: 'Yo debo' }
const STATUS_LABELS = { pendiente: 'Pendiente', parcial: 'Parcial', saldada: 'Saldada' }

export default function Deudas() {
  const { data: debts, isLoading } = useDebts()
  const { data: accounts } = useAccounts()
  const { create, remove, pay, unpay } = useDebtMutations()

  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ counterparty: '', type: 'me_deben', total_amount: '', due_date: '', note: '' })
  const [error, setError] = useState('')

  const [payOpen, setPayOpen] = useState(null) // deuda seleccionada para pagar
  const [payForm, setPayForm] = useState({ amount: '', account_id: '', paid_on: todayISO() })
  const [payError, setPayError] = useState('')

  const accName = (id) => (accounts || []).find((a) => a.id === id)?.name || '—'

  const openNew = () => {
    setForm({ counterparty: '', type: 'me_deben', total_amount: '', due_date: '', note: '' })
    setError('')
    setOpen(true)
  }

  const save = async () => {
    setError('')
    const total = parseFloat(form.total_amount)
    if (!form.counterparty.trim()) return setError('El nombre del tercero es obligatorio')
    if (!total || total <= 0) return setError('Importe inválido')
    try {
      await create.mutateAsync({
        counterparty: form.counterparty,
        type: form.type,
        total_amount: total,
        due_date: form.due_date || null,
        note: form.note || null,
      })
      setOpen(false)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error al guardar')
    }
  }

  const openPay = (d) => {
    setPayOpen(d)
    setPayForm({ amount: String(d.pending), account_id: accounts?.[0]?.id || '', paid_on: todayISO() })
    setPayError('')
  }

  const submitPay = async () => {
    setPayError('')
    const amount = parseFloat(payForm.amount)
    if (!amount || amount <= 0) return setPayError('Importe inválido')
    if (!payForm.account_id) return setPayError('Elegí una cuenta')
    try {
      await pay.mutateAsync({ id: payOpen.id, amount, account_id: Number(payForm.account_id), paid_on: payForm.paid_on })
      setPayOpen(null)
    } catch (e) {
      setPayError(e?.response?.data?.detail || 'Error al registrar el pago')
    }
  }

  const del = async (d) => {
    if (window.confirm(`¿Eliminar la deuda con "${d.counterparty}"?`)) await remove.mutateAsync(d.id)
  }
  const delPayment = async (d, p) => {
    if (window.confirm('¿Eliminar este pago? Se revertirá el saldo.')) await unpay.mutateAsync({ id: d.id, paymentId: p.id })
  }

  if (isLoading) return <Spinner />

  const porCobrar = (debts || []).filter((d) => d.type === 'me_deben').reduce((s, d) => s + parseFloat(d.pending), 0)
  const porPagar = (debts || []).filter((d) => d.type === 'yo_debo').reduce((s, d) => s + parseFloat(d.pending), 0)

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-head">
        <h1>Deudas</h1>
        <button className="btn btn-primary" onClick={openNew}>
          + Nueva
        </button>
      </div>

      <div className="grid grid-2">
        <Card title="Me deben (por cobrar)">
          <div className="stat-value amount-pos">{fmtEur(porCobrar)}</div>
        </Card>
        <Card title="Yo debo (por pagar)">
          <div className="stat-value amount-neg">{fmtEur(porPagar)}</div>
        </Card>
      </div>

      {(!debts || debts.length === 0) && <Empty>No hay deudas registradas</Empty>}

      <div className="grid grid-auto">
        {(debts || []).map((d) => {
          const percent = (parseFloat(d.paid) / parseFloat(d.total_amount)) * 100
          return (
            <Card key={d.id}>
              <div className="section-head" style={{ margin: 0 }}>
                <strong>{d.counterparty}</strong>
                <div>
                  <button className="icon-btn" onClick={() => del(d)}>🗑️</button>
                </div>
              </div>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '4px 0 8px' }}>
                <Chip>{DEBT_LABELS[d.type]}</Chip>
                <Chip>{STATUS_LABELS[d.status]}</Chip>
                {d.due_date && <Chip>Vence {fmtDate(d.due_date)}</Chip>}
              </div>
              <div className="muted">
                {fmtEur(d.paid)} de {fmtEur(d.total_amount)} · queda {fmtEur(d.pending)}
              </div>
              <Progress percent={percent} />
              {d.status !== 'saldada' && (
                <button className="btn btn-sm btn-primary btn-block" style={{ marginTop: 10 }} onClick={() => openPay(d)}>
                  Registrar pago
                </button>
              )}
              {d.payments?.length > 0 && (
                <div className="list" style={{ marginTop: 8 }}>
                  {d.payments.map((p) => (
                    <div className="list-row" key={p.id}>
                      <div className="grow muted">
                        {fmtDate(p.paid_on)} · {accName(p.account_id)}
                      </div>
                      <div>{fmtEur(p.amount)}</div>
                      <button className="icon-btn" onClick={() => delPayment(d, p)}>
                        🗑️
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          )
        })}
      </div>

      {open && (
        <Modal title="Nueva deuda" onClose={() => setOpen(false)}>
          <Field label="Tercero">
            <input value={form.counterparty} onChange={(e) => setForm({ ...form, counterparty: e.target.value })} placeholder="Nombre" />
          </Field>
          <Field label="Tipo">
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}>
              <option value="me_deben">Me deben</option>
              <option value="yo_debo">Yo debo</option>
            </select>
          </Field>
          <Field label="Importe total (€)">
            <input type="number" step="0.01" value={form.total_amount} onChange={(e) => setForm({ ...form, total_amount: e.target.value })} />
          </Field>
          <Field label="Vencimiento (opcional)">
            <input type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} />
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

      {payOpen && (
        <Modal title={`Pago — ${payOpen.counterparty}`} onClose={() => setPayOpen(null)}>
          <Field label="Importe (€)">
            <input type="number" step="0.01" value={payForm.amount} onChange={(e) => setPayForm({ ...payForm, amount: e.target.value })} />
          </Field>
          <Field label={payOpen.type === 'yo_debo' ? 'Pagar desde la cuenta' : 'Cobrar en la cuenta'}>
            <select value={payForm.account_id} onChange={(e) => setPayForm({ ...payForm, account_id: Number(e.target.value) })}>
              <option value="">Elegir…</option>
              {(accounts || []).map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Fecha">
            <input type="date" value={payForm.paid_on} onChange={(e) => setPayForm({ ...payForm, paid_on: e.target.value })} />
          </Field>
          <div className="error-text">{payError}</div>
          <button className="btn btn-primary btn-block" onClick={submitPay}>
            Registrar pago
          </button>
        </Modal>
      )}
    </div>
  )
}
