import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import Alert from '../components/Alert'
import FormField from '../components/FormField'
import api, { errorMessage } from '../services/api'

const EMPTY = {
  source: '', destination: '', departure_datetime: '',
  total_seats: '3', price_per_seat: '', vehicle_details: '', description: '',
}

export default function PublishRide() {
  const navigate = useNavigate()
  const [form, setForm] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  function validate() {
    const e = {}
    if (form.source.trim().length < 2) e.source = 'Enter the starting city.'
    if (form.destination.trim().length < 2) e.destination = 'Enter the destination city.'
    if (form.source.trim() && form.source.trim().toLowerCase() === form.destination.trim().toLowerCase())
      e.destination = 'Source and destination must be different.'
    if (!form.departure_datetime) e.departure_datetime = 'Choose a departure date and time.'
    else if (new Date(form.departure_datetime) <= new Date()) e.departure_datetime = 'Departure must be in the future.'
    const seats = Number(form.total_seats)
    if (!Number.isInteger(seats) || seats < 1 || seats > 8) e.total_seats = 'Choose between 1 and 8 seats.'
    if (!(Number(form.price_per_seat) > 0)) e.price_per_seat = 'Enter a price greater than zero.'
    if (form.vehicle_details.trim().length < 3) e.vehicle_details = 'Enter the vehicle model and number.'
    return e
  }

  async function handleSubmit(ev) {
    ev.preventDefault()
    setServerError('')
    const e = validate()
    setErrors(e)
    if (Object.keys(e).length) return
    setBusy(true)
    try {
      const { data } = await api.post('/rides/', {
        source: form.source.trim(),
        destination: form.destination.trim(),
        // datetime-local has no timezone; new Date() reads it as local time, toISOString makes it UTC
        departure_datetime: new Date(form.departure_datetime).toISOString(),
        total_seats: Number(form.total_seats),
        price_per_seat: form.price_per_seat,
        vehicle_details: form.vehicle_details.trim(),
        description: form.description.trim(),
      })
      navigate(`/rides/${data.id}`)
    } catch (err) {
      const data = err.response?.data
      if (data && typeof data === 'object' && !data.detail) {
        const mapped = {}
        Object.entries(data).forEach(([k, v]) => { mapped[k] = Array.isArray(v) ? v[0] : String(v) })
        setErrors(mapped)
      } else {
        setServerError(errorMessage(err))
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container page">
      <h1 className="page-title">Offer a ride</h1>
      <p className="page-sub">Tell passengers where you are going and what a seat costs.</p>
      <form className="card stack" onSubmit={handleSubmit} noValidate>
        <Alert>{serverError}</Alert>
        <div className="form-grid">
          <FormField label="Leaving from" name="source" value={form.source} onChange={set('source')} error={errors.source} />
          <FormField label="Going to" name="destination" value={form.destination} onChange={set('destination')} error={errors.destination} />
          <FormField label="Departure" name="departure_datetime" type="datetime-local"
            value={form.departure_datetime} onChange={set('departure_datetime')} error={errors.departure_datetime} />
          <FormField label="Seats offered" name="total_seats" type="number" min="1" max="8"
            value={form.total_seats} onChange={set('total_seats')} error={errors.total_seats} />
          <FormField label="Price per seat (₹)" name="price_per_seat" type="number" min="1" step="0.01"
            value={form.price_per_seat} onChange={set('price_per_seat')} error={errors.price_per_seat} />
          <FormField label="Vehicle" name="vehicle_details" placeholder="e.g. Honda City MH12AB1234"
            value={form.vehicle_details} onChange={set('vehicle_details')} error={errors.vehicle_details} />
          <div className="full">
            <FormField label="Notes for passengers (optional)" name="description" as="textarea" rows="3"
              hint="Stops, luggage space, music, smoking rules…"
              value={form.description} onChange={set('description')} error={errors.description} />
          </div>
        </div>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Publishing…' : 'Publish ride'}</button>
      </form>
    </div>
  )
}
