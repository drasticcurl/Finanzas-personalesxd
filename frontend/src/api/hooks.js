import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import api from './client'

// Helper para invalidar varias claves tras una mutación.
function useInvalidate(keys) {
  const qc = useQueryClient()
  return () => keys.forEach((k) => qc.invalidateQueries({ queryKey: [k] }))
}

// ---------- Cuentas ----------
export const useAccounts = () =>
  useQuery({ queryKey: ['accounts'], queryFn: () => api.get('/accounts').then((r) => r.data) })

export function useAccountMutations() {
  const invalidate = useInvalidate(['accounts', 'dashboard', 'transactions'])
  const create = useMutation({ mutationFn: (d) => api.post('/accounts', d), onSuccess: invalidate })
  const update = useMutation({ mutationFn: ({ id, ...d }) => api.put(`/accounts/${id}`, d), onSuccess: invalidate })
  const remove = useMutation({ mutationFn: (id) => api.delete(`/accounts/${id}`), onSuccess: invalidate })
  return { create, update, remove }
}

// ---------- Categorías ----------
export const useCategories = () =>
  useQuery({ queryKey: ['categories'], queryFn: () => api.get('/categories').then((r) => r.data) })

export function useCategoryMutations() {
  const invalidate = useInvalidate(['categories'])
  const create = useMutation({ mutationFn: (d) => api.post('/categories', d), onSuccess: invalidate })
  const update = useMutation({ mutationFn: ({ id, ...d }) => api.put(`/categories/${id}`, d), onSuccess: invalidate })
  const remove = useMutation({ mutationFn: (id) => api.delete(`/categories/${id}`), onSuccess: invalidate })
  return { create, update, remove }
}

// ---------- Movimientos ----------
export const useTransactions = (params = {}) =>
  useQuery({
    queryKey: ['transactions', params],
    queryFn: () => api.get('/transactions', { params }).then((r) => r.data),
  })

export function useTransactionMutations() {
  const invalidate = useInvalidate(['transactions', 'accounts', 'dashboard', 'budgets'])
  const create = useMutation({ mutationFn: (d) => api.post('/transactions', d), onSuccess: invalidate })
  const transfer = useMutation({ mutationFn: (d) => api.post('/transactions/transfer', d), onSuccess: invalidate })
  const update = useMutation({ mutationFn: ({ id, ...d }) => api.put(`/transactions/${id}`, d), onSuccess: invalidate })
  const remove = useMutation({ mutationFn: (id) => api.delete(`/transactions/${id}`), onSuccess: invalidate })
  return { create, transfer, update, remove }
}

// ---------- Presupuestos ----------
export const useBudgets = () =>
  useQuery({ queryKey: ['budgets'], queryFn: () => api.get('/budgets').then((r) => r.data) })

export function useBudgetMutations() {
  const invalidate = useInvalidate(['budgets'])
  const create = useMutation({ mutationFn: (d) => api.post('/budgets', d), onSuccess: invalidate })
  const update = useMutation({ mutationFn: ({ id, ...d }) => api.put(`/budgets/${id}`, d), onSuccess: invalidate })
  const remove = useMutation({ mutationFn: (id) => api.delete(`/budgets/${id}`), onSuccess: invalidate })
  return { create, update, remove }
}

// ---------- Recurrentes ----------
export const useRecurring = () =>
  useQuery({ queryKey: ['recurring'], queryFn: () => api.get('/recurring').then((r) => r.data) })

export function useRecurringMutations() {
  const invalidate = useInvalidate(['recurring'])
  const create = useMutation({ mutationFn: (d) => api.post('/recurring', d), onSuccess: invalidate })
  const update = useMutation({ mutationFn: ({ id, ...d }) => api.put(`/recurring/${id}`, d), onSuccess: invalidate })
  const remove = useMutation({ mutationFn: (id) => api.delete(`/recurring/${id}`), onSuccess: invalidate })
  return { create, update, remove }
}

// ---------- Deudas ----------
export const useDebts = () =>
  useQuery({ queryKey: ['debts'], queryFn: () => api.get('/debts').then((r) => r.data) })

export function useDebtMutations() {
  const invalidate = useInvalidate(['debts', 'accounts', 'dashboard'])
  const create = useMutation({ mutationFn: (d) => api.post('/debts', d), onSuccess: invalidate })
  const update = useMutation({ mutationFn: ({ id, ...d }) => api.put(`/debts/${id}`, d), onSuccess: invalidate })
  const remove = useMutation({ mutationFn: (id) => api.delete(`/debts/${id}`), onSuccess: invalidate })
  const pay = useMutation({ mutationFn: ({ id, ...d }) => api.post(`/debts/${id}/payments`, d), onSuccess: invalidate })
  const unpay = useMutation({
    mutationFn: ({ id, paymentId }) => api.delete(`/debts/${id}/payments/${paymentId}`),
    onSuccess: invalidate,
  })
  return { create, update, remove, pay, unpay }
}

// ---------- Metas ----------
export const useGoals = () =>
  useQuery({ queryKey: ['goals'], queryFn: () => api.get('/goals').then((r) => r.data) })

export function useGoalMutations() {
  const invalidate = useInvalidate(['goals'])
  const create = useMutation({ mutationFn: (d) => api.post('/goals', d), onSuccess: invalidate })
  const update = useMutation({ mutationFn: ({ id, ...d }) => api.put(`/goals/${id}`, d), onSuccess: invalidate })
  const remove = useMutation({ mutationFn: (id) => api.delete(`/goals/${id}`), onSuccess: invalidate })
  const contribute = useMutation({
    mutationFn: ({ id, ...d }) => api.post(`/goals/${id}/contributions`, d),
    onSuccess: invalidate,
  })
  const uncontribute = useMutation({
    mutationFn: ({ id, contributionId }) => api.delete(`/goals/${id}/contributions/${contributionId}`),
    onSuccess: invalidate,
  })
  return { create, update, remove, contribute, uncontribute }
}

// ---------- Usuarios ----------
export const useUsers = () =>
  useQuery({ queryKey: ['users'], queryFn: () => api.get('/auth/users').then((r) => r.data) })

// ---------- Dashboard / reportes ----------
export const useDashboardSummary = () =>
  useQuery({ queryKey: ['dashboard', 'summary'], queryFn: () => api.get('/dashboard/summary').then((r) => r.data) })

export const useByCategory = (params = {}) =>
  useQuery({
    queryKey: ['dashboard', 'by-category', params],
    queryFn: () => api.get('/reports/by-category', { params }).then((r) => r.data),
  })

export const useMonthlyEvolution = (months = 6) =>
  useQuery({
    queryKey: ['dashboard', 'monthly', months],
    queryFn: () => api.get('/reports/monthly-evolution', { params: { months } }).then((r) => r.data),
  })

export const useRecent = (limit = 8) =>
  useQuery({
    queryKey: ['dashboard', 'recent', limit],
    queryFn: () => api.get('/reports/recent', { params: { limit } }).then((r) => r.data),
  })
