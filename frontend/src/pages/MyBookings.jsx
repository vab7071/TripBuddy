import { useCallback, useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import Alert from '../components/Alert'
import BookingCard from '../components/BookingCard'
import Spinner from '../components/Spinner'
import api, { errorMessage } from '../services/api'

const TABS = [
  ['', 'All'],
  ['pending', 'Pending'],
  ['confirmed', 'Confirmed'],
  ['rejected', 'Rejected'],
  ['cancelled', 'Cancelled'],
]

export default function MyBookings() {
  const location = useLocation()
  const [tab, setTab] = useState('')
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState(location.state?.justBooked ? 'Request sent. The driver will review it.' : '')
  const [busyId, setBusyId] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/bookings/', { params: tab ? { booking_status: tab } : {} })
      setData(data)
      setError('')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [tab])

  useEffect(() => { load() }, [load])

  async function cancel(booking) {
    if (!window.confirm('Cancel this booking?')) return
    setBusyId(booking.id)
    setNotice('')
    setError('')
    try {
      await api.post(`/bookings/${booking.id}/cancel/`)
      setNotice('Booking cancelled.')
      await load()
    } catch (err) {
      setError(errorMessage(err)) // e.g. the 2-hour rule, straight from the server
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="container page">
      <h1 className="page-title">My bookings</h1>
      <p className="page-sub">Rides you have requested as a passenger.</p>

      <div className="tabs">
        {TABS.map(([value, label]) => (
          <button key={label} className={`tab ${tab === value ? 'active' : ''}`} onClick={() => setTab(value)}>{label}</button>
        ))}
      </div>

      <div className="stack">
        <Alert type="success">{notice}</Alert>
        <Alert>{error}</Alert>
        {loading && <Spinner />}
        {!loading && data && data.results.length === 0 && (
          <div className="empty card"><h3>No bookings here yet</h3><p>Find a ride and request a seat.</p></div>
        )}
        {!loading && data && data.results.map((b) => {
          const active = ['pending', 'confirmed'].includes(b.booking_status)
          const departed = new Date(b.ride.departure_datetime) <= new Date()
          return (
            <BookingCard
              key={b.id}
              booking={b}
              role="passenger"
              actions={active && !departed && (
                <button className="btn btn-outline btn-sm" disabled={busyId === b.id} onClick={() => cancel(b)}>
                  {busyId === b.id ? 'Cancelling…' : 'Cancel booking'}
                </button>
              )}
            />
          )
        })}
      </div>
    </div>
  )
}
