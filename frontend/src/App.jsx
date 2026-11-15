import { useEffect, useState } from 'react'
import api from './services/api'
import { useAuth } from './context/AuthContext'

export default function App() {
  const { user, loading, login, logout } = useAuth()
  const [rides, setRides] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/rides/').then((r) => setRides(r.data.count)).catch(() => setError('API unreachable'))
  }, [])

  if (loading) return <p>Loading...</p>
  return (
    <div style={{ fontFamily: 'sans-serif', padding: 24 }}>
      <h1>TripBuddy: connection test</h1>
      <p>Upcoming rides from the API: {rides ?? '...'} {error}</p>
      <p>Logged in as: {user ? user.full_name : 'nobody'}</p>
      {user
        ? <button onClick={logout}>Log out</button>
        : <button onClick={() => login('driver@tripbuddy.com', 'Maple!River#842')}>Log in as demo driver</button>}
    </div>
  )
}
