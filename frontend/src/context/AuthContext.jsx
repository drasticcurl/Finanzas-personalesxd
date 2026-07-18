import { createContext, useContext, useEffect, useState } from 'react'
import api, { PIN_TOKEN_KEY, USER_KEY, USER_NAME_KEY } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [pinToken, setPinToken] = useState(() => localStorage.getItem(PIN_TOKEN_KEY))
  const [userKey, setUserKey] = useState(() => localStorage.getItem(USER_KEY))
  const [userName, setUserName] = useState(() => localStorage.getItem(USER_NAME_KEY))
  const [pinEnabled, setPinEnabled] = useState(true)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/auth/config')
      .then((r) => setPinEnabled(r.data.pin_enabled))
      .catch(() => setPinEnabled(true))
      .finally(() => setLoading(false))
  }, [])

  const savePinToken = (token) => {
    localStorage.setItem(PIN_TOKEN_KEY, token)
    setPinToken(token)
  }

  const selectUser = (key, name) => {
    localStorage.setItem(USER_KEY, key)
    localStorage.setItem(USER_NAME_KEY, name)
    setUserKey(key)
    setUserName(name)
  }

  const logoutUser = () => {
    localStorage.removeItem(USER_KEY)
    localStorage.removeItem(USER_NAME_KEY)
    setUserKey(null)
    setUserName(null)
  }

  // ¿Puede pasar la barrera del PIN?
  const pinOk = !pinEnabled || !!pinToken

  return (
    <AuthContext.Provider
      value={{
        pinToken,
        userKey,
        userName,
        pinEnabled,
        pinOk,
        loading,
        savePinToken,
        selectUser,
        logoutUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
