import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Alert from '../components/Alert'
import BookingCard from '../components/BookingCard'
import Spinner from '../components/Spinner'
import api, { errorMessage } from '../services/api'
import { formatDateTime, formatPrice } from '../services/format'

export default function DriverDashboard() {
  const [requests, setRequests] = useState(null)
  const [rides, setRides] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState('')

  const load = useCallback(async () => {
    try {
      const [inc, mine] = await Promise.all([api.get('/bookings/incoming/'), api.get('/rides/mine/')])
      setRequests(inc.data.results)
      setRides(mine.data.results)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  async function run(key, url, successMessage, confirmText) {
    if (confirmText && !window.confirm(confirmText)) return
    setBusy(key)
    setError('')
    setNotice('')
    try {
      await api.post(url)
      setNotice(successMessage)
      await load()
    } catch (err) {
      setError(errorMessage(err)) // e.g. "only 1 seat(s) left" (409) comes straight from the server
    } finally {
      setBusy('')
    }
  }

  if (loading) return <div className="container page"><Spinner /></div>

  const pending = (requests || []).filter((b) => b.booking_status === 'pending')
  const others = (requests || []).filter((b) => b.booking_status !== 'pending')

  return (
    <div className="container page">
      <div className="row spread">
        <div>
          <h1 className="page-title">Driver dashboard</h1>
          <p className="page-sub">Answer booking requests and manage your rides.</p>
        </div>
        <Link to="/publish" className="btn btn-primary">+ Offer a ride</Link>
      </div>

      <div className="stack">
        <Alert type="success">{notice}</Alert>
        <Alert>{error}</Alert>
      </div>

      <h2 className="section-title">Requests waiting for you ({pending.length})</h2>
      <div className="stack">
        {pending.length === 0 && <div className="empty card">No pending requests.</div>}
        {pending.map((b) => (
          <BookingCard key={b.id} booking={b} role="driver" actions={
            <>
              <button className="btn btn-primary btn-sm" disabled={busy === `a${b.id}`}
                onClick={() => run(`a${b.id}`, `/bookings/${b.id}/approve/`, 'Request approved.')}>
                {busy === `a${b.id}` ? 'Approving…' : 'Approve'}
              </button>
              <button className="btn btn-outline btn-sm" disabled={busy === `r${b.id}`}
                onClick={() => run(`r${b.id}`, `/bookings/${b.id}/reject/`, 'Request rejected.', 'Reject this request?')}>
                Reject
              </button>
            </>
          } />
        ))}
      </div>

      <h2 className="section-title">My rides</h2>
      <div className="stack">
        {rides && rides.length === 0 && <div className="empty card">You have not offered any rides yet.</div>}
        {rides && rides.map((r) => {
          const departed = new Date(r.departure_datetime) <= new Date()
          return (
            <div className="card item" key={r.id}>
              <div>
                <div className="row">
                  <Link to={`/rides/${r.id}`} className="route" style={{ textDecoration: 'none' }}>
                    {r.source}<span className="arrow">→</span>{r.destination}
                  </Link>
                  <span className={`badge badge-${r.status}`}>{r.status}</span>
                </div>
                <div className="meta">
                  <span>🗓 {formatDateTime(r.departure_datetime)}</span>
                  <span>💺 {r.available_seats} of {r.total_seats} free</span>
                  <span>💰 {formatPrice(r.price_per_seat)} / seat</span>
                </div>
              </div>
              <div className="item-actions">
                {r.status === 'scheduled' && !departed && (
                  <button className="btn btn-outline btn-sm" disabled={busy === `c${r.id}`}
                    onClick={() => run(`c${r.id}`, `/rides/${r.id}/cancel/`, 'Ride cancelled. Passengers were notified through their bookings.', 'Cancel this ride and all its bookings?')}>
                    Cancel ride
                  </button>
                )}
                {r.status === 'scheduled' && departed && (
                  <button className="btn btn-primary btn-sm" disabled={busy === `d${r.id}`}
                    onClick={() => run(`d${r.id}`, `/rides/${r.id}/complete/`, 'Ride marked completed. Passengers can now review you.')}>
                    Mark completed
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>

      {others.length > 0 && (
        <>
          <h2 className="section-title">Answered requests</h2>
          <div className="stack">
            {others.map((b) => <BookingCard key={b.id} booking={b} role="driver" />)}
          </div>
        </>
      )}
    </div>
  )
}
