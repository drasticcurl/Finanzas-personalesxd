import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './context/AuthContext'
import Layout from './components/Layout'
import { Spinner } from './components/ui'
import PinScreen from './pages/PinScreen'
import LoginScreen from './pages/LoginScreen'
import Dashboard from './pages/Dashboard'
import Movimientos from './pages/Movimientos'
import Cuentas from './pages/Cuentas'
import Presupuestos from './pages/Presupuestos'
import Recurrentes from './pages/Recurrentes'
import Deudas from './pages/Deudas'
import Metas from './pages/Metas'
import Categorias from './pages/Categorias'

export default function App() {
  const { loading, pinOk, userKey } = useAuth()

  if (loading) {
    return (
      <div className="center-screen">
        <Spinner />
      </div>
    )
  }

  if (!pinOk) return <PinScreen />
  if (!userKey) return <LoginScreen />

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/movimientos" element={<Movimientos />} />
        <Route path="/cuentas" element={<Cuentas />} />
        <Route path="/presupuestos" element={<Presupuestos />} />
        <Route path="/recurrentes" element={<Recurrentes />} />
        <Route path="/deudas" element={<Deudas />} />
        <Route path="/metas" element={<Metas />} />
        <Route path="/categorias" element={<Categorias />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  )
}
