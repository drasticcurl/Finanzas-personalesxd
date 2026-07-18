import { useState } from 'react'
import { useCategories, useCategoryMutations } from '../api/hooks'
import { Card, Modal, Field, Spinner, Empty, Chip } from '../components/ui'

export default function Categorias() {
  const { data: categories, isLoading } = useCategories()
  const { create, remove } = useCategoryMutations()

  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ name: '', type: 'gasto', parent_id: '' })
  const [error, setError] = useState('')

  const openNew = () => {
    setForm({ name: '', type: 'gasto', parent_id: '' })
    setError('')
    setOpen(true)
  }

  const save = async () => {
    setError('')
    if (!form.name.trim()) return setError('El nombre es obligatorio')
    try {
      await create.mutateAsync({
        name: form.name,
        type: form.type,
        parent_id: form.parent_id ? Number(form.parent_id) : null,
      })
      setOpen(false)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Error al guardar')
    }
  }

  const del = async (c) => {
    if (window.confirm(`¿Archivar la categoría "${c.name}"?`)) await remove.mutateAsync(c.id)
  }

  if (isLoading) return <Spinner />

  const gasto = (categories || []).filter((c) => c.type === 'gasto')
  const ingreso = (categories || []).filter((c) => c.type === 'ingreso')

  const renderGroup = (list) =>
    list.map((c) => (
      <Card key={c.id}>
        <div className="section-head" style={{ margin: 0 }}>
          <strong>{c.name}</strong>
          <button className="icon-btn" onClick={() => del(c)}>🗑️</button>
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 8 }}>
          {(c.children || []).length === 0 ? (
            <span className="muted">Sin subcategorías</span>
          ) : (
            (c.children || []).map((ch) => (
              <span key={ch.id} className="chip" style={{ cursor: 'pointer' }} onClick={() => del(ch)} title="Archivar">
                {ch.name} ✕
              </span>
            ))
          )}
        </div>
      </Card>
    ))

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-head">
        <h1>Categorías</h1>
        <button className="btn btn-primary" onClick={openNew}>
          + Nueva
        </button>
      </div>

      <h2>Gasto</h2>
      {gasto.length === 0 ? <Empty>Sin categorías de gasto</Empty> : <div className="grid grid-auto">{renderGroup(gasto)}</div>}

      <h2>Ingreso</h2>
      {ingreso.length === 0 ? <Empty>Sin categorías de ingreso</Empty> : <div className="grid grid-auto">{renderGroup(ingreso)}</div>}

      {open && (
        <Modal title="Nueva categoría" onClose={() => setOpen(false)}>
          <Field label="Nombre">
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </Field>
          <Field label="Tipo">
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value, parent_id: '' })}>
              <option value="gasto">Gasto</option>
              <option value="ingreso">Ingreso</option>
            </select>
          </Field>
          <Field label="Categoría padre (opcional → crea subcategoría)">
            <select value={form.parent_id} onChange={(e) => setForm({ ...form, parent_id: e.target.value })}>
              <option value="">Ninguna (categoría grande)</option>
              {(categories || [])
                .filter((c) => c.type === form.type)
                .map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
            </select>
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
