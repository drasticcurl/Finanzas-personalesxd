// Formateo en español / euros.

const eur = new Intl.NumberFormat('es-ES', {
  style: 'currency',
  currency: 'EUR',
  minimumFractionDigits: 2,
})

export function fmtEur(amount) {
  const n = typeof amount === 'string' ? parseFloat(amount) : (amount ?? 0)
  return eur.format(Number.isFinite(n) ? n : 0)
}

export function fmtDate(iso) {
  if (!iso) return ''
  const d = new Date(iso + (iso.length === 10 ? 'T00:00:00' : ''))
  return d.toLocaleDateString('es-ES', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

export function todayISO() {
  return new Date().toISOString().slice(0, 10)
}

export const ACCOUNT_TYPE_LABELS = {
  efectivo: 'Efectivo',
  banco: 'Banco',
  tarjeta_credito: 'Tarjeta de crédito',
  billetera: 'Billetera',
  cripto_estable: 'Cripto estable',
  otros: 'Otros',
}

export const OWNER_LABELS = {
  lucho: 'Lucho',
  abril: 'Abril',
  compartida: 'Compartida',
}

export const TX_TYPE_LABELS = {
  gasto: 'Gasto',
  ingreso: 'Ingreso',
  transferencia: 'Transferencia',
}
