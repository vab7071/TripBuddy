import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import Alert from '../components/Alert'
import Spinner from '../components/Spinner'
import { useAuth } from '../context/AuthContext'
import api, { errorMessage } from '../services/api'
import { formatDateTime, formatPrice, initials, ratingText } from '../services/format'

export default function RideDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [ride, setRide] = useState(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')
  const [seats, setSeats] = useState(1)
  const [busy, setBusy] = useState(false)
  const [bookError, setBookError] = useState('')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    api.get(`/rides/${id}/`)
      .then((res) => { if (!cancelled) setRide(res.data) })
      .catch((err) => {
        if (cancelled) return
        setLoadError(err.response?.status === 404 ? 'This ride does not exist.' : errorMessage(err))
      })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [id])

  async function requestSeats(e) {
    e.preventDefault()
    setBookError('')
    setBusy(true)
    try {
      await api.post('/bookings/', { ride: ride.id, seats_requested: Number(seats) })
      navigate('/bookings', { state: { justBooked: true } })
    } catch (err) {
      setBookError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <div className="container page"><Spinner /></div>
  if (loadError) {
    return (
      <div className="container page">
        <Alert>{loadError}</Alert>
        <p><Link to="/search">← Back to search</Link></p>
      </div>
    )
  }

  const isDriver = user && ride.driver.id === user.id
  const open = ride.status === 'scheduled' && new Date(ride.departure_datetime) > new Date()
  const maxSeats = Math.max(1, Math.min(ride.available_seats, 8))
  const total = Number(ride.price_per_seat) * Number(seats || 0)

  return (
    <div className="container page">
      <p><Link to="/search">← Back to search</Link></p>
      <div className="detail-grid">
        <div className="card">
          <div className="row spread">
            <h1 className="page-title" style={{ fontSize: '1.8rem' }}>
              {ride.source} <span style={{ color: 'var(--orange-500)' }}>→</span> {ride.destination}
            </h1>
            <span className={`badge badge-${ride.status}`}>{ride.status}</span>
          </div>

          <div className="facts">
            <div className="fact"><span>Departure</span><strong>{formatDateTime(ride.departure_datetime)}</strong></div>
            <div className="fact"><span>Price per seat</span><strong>{formatPrice(ride.price_per_seat)}</strong></div>
            <div className="fact"><span>Seats left</span><strong>{ride.available_seats} of {ride.total_seats}</strong></div>
            <div className="fact"><span>Vehicle</span><strong>{ride.vehicle_details}</strong></div>
          </div>

          {ride.description && (<><h3>About this ride</h3><p>{ride.description}</p></>)}

          <h3>Driver</h3>
          <div className="driver-box">
            <div className="avatar">{initials(ride.driver.full_name)}</div>
            <div>
              <strong>{ride.driver.full_name}</strong><br />
              <span className="stars">{ratingText(ride.driver.rating)}</span>
            </div>
          </div>
        </div>

        <aside className="card stack">
          <h2 style={{ marginBottom: 0 }}>Book this ride</h2>
          {isDriver ? (
            <Alert type="info">This is your ride. Manage requests from the Driver page.</Alert>
          ) : !open ? (
            <Alert type="info">This ride is no longer open for booking.</Alert>
          ) : ride.available_seats === 0 ? (
            <Alert type="info">All seats are taken.</Alert>
          ) : !user ? (
            <>
              <p>Log in to request a seat on this ride.</p>
              <Link className="btn btn-primary" to="/login" state={{ from: location.pathname }}>Log in to book</Link>
            </>
          ) : (
            <form className="stack" onSubmit={requestSeats}>
              <Alert>{bookError}</Alert>
              <div className="field">
                <label htmlFor="seats">Seats</label>
                <select id="seats" value={seats} onChange={(e) => setSeats(e.target.value)}>
                  {Array.from({ length: maxSeats }, (_, i) => i + 1).map((n) => (
                    <option key={n} value={n}>{n}</option>
                  ))}
                </select>
              </div>
              <div className="total-line"><span>Total</span><span>{formatPrice(total)}</span></div>
              <p className="hint" style={{ margin: 0, fontSize: '.85rem', color: 'var(--muted)' }}>
                Your request goes to the driver for approval. You are charged nothing here, and seats are held only once the driver confirms.
              </p>
              <button className="btn btn-primary btn-block" disabled={busy}>
                {busy ? 'Sending request…' : 'Request seats'}
              </button>
            </form>
          )}
        </aside>
      </div>
    </div>
  )
}
