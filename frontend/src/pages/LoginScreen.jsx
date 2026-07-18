import { useUsers } from '../api/hooks'
import { useAuth } from '../context/AuthContext'
import { Spinner } from '../components/ui'

export default function LoginScreen() {
  const { data: users, isLoading } = useUsers()
  const { selectUser } = useAuth()

  return (
    <div className="center-screen">
      <div className="glass auth-card">
        <div style={{ fontSize: '2.4rem' }}>👋</div>
        <h2>¿Quién sos?</h2>
        <p className="muted">Elegí tu perfil para continuar</p>
        {isLoading ? (
          <Spinner />
        ) : (
          <div className="user-choice">
            {(users || []).map((u) => (
              <button key={u.key} className="btn btn-primary" onClick={() => selectUser(u.key, u.display_name)}>
                {u.display_name}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
