import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../components/Alert'
import ReviewForm from '../components/ReviewForm'
import Spinner from '../components/Spinner'
import { useAuth } from '../context/AuthContext'
import api, { errorMessage } from '../services/api'
import { formatDateTime, formatPrice } from '../services/format'

export default function Dashboard() {
  const { user } = useAuth()
  const [bookings, setBookings] = useState(null)
  const [pending, setPending] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = useCallback(async () => {
    try {
      const [b, p] = await Promise.all([api.get('/bookings/'), api.get('/reviews/pending/')])
      setBookings(b.data.results)
      setPending(p.data)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  if (loading) return <div className="container page"><Spinner /></div>

  const all = bookings || []
  const count = (s) => all.filter((b) => b.booking_status === s).length
  const upcoming = all.filter(
    (b) => b.booking_status === 'confirmed' && new Date(b.ride.departure_datetime) > new Date(),
  )
  const spent = all
    .filter((b) => b.booking_status === 'confirmed')
    .reduce((sum, b) => sum + Number(b.total_price), 0)

  return (
    <div className="container page">
      <h1 className="page-title">Hello, {user.full_name.split(' ')[0]}</h1>
      <p className="page-sub">Your trips at a glance.</p>

      <div className="stack">
        <Alert>{error}</Alert>
        <Alert type="success">{notice}</Alert>
      </div>

      <div className="stat-grid">
        <div className="card stat"><strong>{all.length}</strong><span>Total requests</span></div>
        <div className="card stat"><strong>{count('pending')}</strong><span>Pending</span></div>
        <div className="card stat"><strong>{count('confirmed')}</strong><span>Confirmed</span></div>
        <div className="card stat"><strong>{formatPrice(spent)}</strong><span>Confirmed trips value</span></div>
      </div>

      <h2 className="section-title">Upcoming confirmed trips</h2>
      <div className="stack">
        {upcoming.length === 0 && (
          <div className="empty card">No confirmed trips yet. <Link to="/search">Find a ride</Link></div>
        )}
        {upcoming.map((b) => (
          <div className="card item" key={b.id}>
            <div>
              <Link to={`/rides/${b.ride.id}`} className="route" style={{ textDecoration: 'none' }}>
                {b.ride.source}<span className="arrow">→</span>{b.ride.destination}
              </Link>
              <div className="meta">
                <span>🗓 {formatDateTime(b.ride.departure_datetime)}</span>
                <span>💺 {b.seats_requested}</span>
                <span>👤 {b.ride.driver.full_name}</span>
                {b.driver_phone && <span>📞 {b.driver_phone}</span>}
              </div>
            </div>
          </div>
        ))}
      </div>

      <h2 className="section-title">Rate your journeys ({pending.length})</h2>
      <div className="stack">
        {pending.length === 0 && <div className="empty card">Nothing to review right now.</div>}
        {pending.map((item) => (
          <ReviewForm key={`${item.ride}-${item.reviewed_user.id}`} item={item}
            onDone={() => { setNotice('Thanks for your review!'); load() }} />
        ))}
      </div>
    </div>
  )
}
