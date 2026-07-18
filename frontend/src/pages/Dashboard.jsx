import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from 'recharts'
import {
  useDashboardSummary,
  useByCategory,
  useMonthlyEvolution,
  useRecent,
} from '../api/hooks'
import { Card, Spinner, Empty } from '../components/ui'
import { fmtEur, fmtDate, TX_TYPE_LABELS } from '../utils/format'

const COLORS = ['#6c8cff', '#a06cff', '#34c77b', '#ffb020', '#ff5d5d', '#2dd4bf', '#f472b6', '#60a5fa']

export default function Dashboard() {
  const { data: summary, isLoading } = useDashboardSummary()
  const { data: byCat } = useByCategory()
  const { data: monthly } = useMonthlyEvolution(6)
  const { data: recent } = useRecent(8)

  if (isLoading) return <Spinner />

  const pieData = (byCat || []).map((c) => ({ name: c.category_name, value: parseFloat(c.total) }))
  const lineData = (monthly || []).map((m) => ({
    mes: m.period_ym.slice(5),
    Gastos: parseFloat(m.expense),
    Ingresos: parseFloat(m.income),
  }))

  return (
    <div className="grid" style={{ gap: 16 }}>
      <h1>Hola 👋</h1>

      {/* KPIs */}
      <div className="grid grid-3">
        <Card title="Saldo total">
          <div className="stat-value">{fmtEur(summary?.total_balance)}</div>
        </Card>
        <Card title={`Gastos ${summary?.period_ym || ''}`}>
          <div className="stat-value amount-neg">{fmtEur(summary?.month_expense)}</div>
        </Card>
        <Card title={`Ingresos ${summary?.period_ym || ''}`}>
          <div className="stat-value amount-pos">{fmtEur(summary?.month_income)}</div>
        </Card>
      </div>

      <div className="grid grid-2">
        {/* Gasto por categoría */}
        <Card title="Gasto por categoría (mes)">
          {pieData.length === 0 ? (
            <Empty>Sin gastos este mes</Empty>
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={90} paddingAngle={2}>
                  {pieData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v) => fmtEur(v)} />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>

        {/* Evolución mensual */}
        <Card title="Evolución mensual">
          {lineData.length === 0 ? (
            <Empty>Sin datos</Empty>
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={lineData}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                <XAxis dataKey="mes" fontSize={12} />
                <YAxis fontSize={12} width={40} />
                <Tooltip formatter={(v) => fmtEur(v)} />
                <Legend />
                <Line type="monotone" dataKey="Gastos" stroke="#ff5d5d" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="Ingresos" stroke="#34c77b" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      {/* Últimos movimientos */}
      <Card title="Últimos movimientos">
        {!recent || recent.length === 0 ? (
          <Empty>Todavía no hay movimientos</Empty>
        ) : (
          <div className="list">
            {recent.map((t) => (
              <div className="list-row" key={t.id}>
                <div className="grow">
                  <div>{TX_TYPE_LABELS[t.type]}</div>
                  <div className="muted">
                    {fmtDate(t.occurred_on)} {t.note ? `· ${t.note}` : ''}
                  </div>
                </div>
                <div className={t.type === 'ingreso' ? 'amount-pos' : t.type === 'gasto' ? 'amount-neg' : 'amount-neutral'}>
                  {t.type === 'gasto' ? '-' : t.type === 'ingreso' ? '+' : ''}
                  {fmtEur(t.amount)}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}
