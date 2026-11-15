import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import Alert from '../components/Alert'
import RideCard from '../components/RideCard'
import Spinner from '../components/Spinner'
import api, { errorMessage } from '../services/api'

const FILTER_KEYS = ['source', 'destination', 'date', 'seats', 'min_price', 'max_price', 'ordering']

export default function Search() {
  const [params, setParams] = useSearchParams()
  const [form, setForm] = useState(() => Object.fromEntries(FILTER_KEYS.map((k) => [k, params.get(k) || ''])))
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const queryString = params.toString()
  const page = Number(params.get('page') || 1)

  // Fetch whenever the URL's query string changes.
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')
    api.get(`/rides/?${queryString}`)
      .then((res) => { if (!cancelled) setData(res.data) })
      .catch((err) => { if (!cancelled) setError(errorMessage(err)) })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [queryString])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  function applyFilters(e) {
    e.preventDefault()
    const next = new URLSearchParams()
    Object.entries(form).forEach(([k, v]) => v.trim() && next.set(k, v.trim()))
    setParams(next) // changing the URL triggers the fetch above (page resets to 1)
  }

  function clearFilters() {
    setForm(Object.fromEntries(FILTER_KEYS.map((k) => [k, ''])))
    setParams({})
  }

  function goToPage(n) {
    const next = new URLSearchParams(params)
    next.set('page', n)
    setParams(next)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const totalPages = data ? Math.ceil(data.count / 10) : 1

  return (
    <div className="container page">
      <h1 className="page-title">Find a ride</h1>
      <p className="page-sub">Search upcoming rides and request a seat.</p>

      <form className="card" onSubmit={applyFilters}>
        <div className="filters">
          <div className="field"><label htmlFor="source">Leaving from</label>
            <input id="source" placeholder="e.g. Pune" value={form.source} onChange={set('source')} /></div>
          <div className="field"><label htmlFor="destination">Going to</label>
            <input id="destination" placeholder="e.g. Mumbai" value={form.destination} onChange={set('destination')} /></div>
          <div className="field"><label htmlFor="date">Date</label>
            <input id="date" type="date" value={form.date} onChange={set('date')} /></div>
          <button className="btn btn-primary" type="submit">Search</button>
        </div>
        <div className="filters-more">
          <div className="field"><label htmlFor="seats">Min. seats</label>
            <input id="seats" type="number" min="1" max="8" value={form.seats} onChange={set('seats')} /></div>
          <div className="field"><label htmlFor="min_price">Min. price (₹)</label>
            <input id="min_price" type="number" min="0" value={form.min_price} onChange={set('min_price')} /></div>
          <div className="field"><label htmlFor="max_price">Max. price (₹)</label>
            <input id="max_price" type="number" min="0" value={form.max_price} onChange={set('max_price')} /></div>
          <div className="field"><label htmlFor="ordering">Sort by</label>
            <select id="ordering" value={form.ordering} onChange={set('ordering')}>
              <option value="">Earliest departure</option>
              <option value="price_per_seat">Cheapest first</option>
              <option value="-price_per_seat">Most expensive first</option>
              <option value="-departure_datetime">Latest departure</option>
            </select></div>
        </div>
        <div className="row" style={{ marginTop: 14 }}>
          <button type="button" className="btn btn-outline btn-sm" onClick={clearFilters}>Clear filters</button>
        </div>
      </form>

      <div className="stack" style={{ marginTop: 24 }}>
        <Alert>{error}</Alert>
        {loading && <Spinner />}
        {!loading && !error && data && data.results.length === 0 && (
          <div className="empty card">
            <h3>No rides found</h3>
            <p>Try a different date or clear some filters.</p>
          </div>
        )}
        {!loading && data && data.results.map((ride) => <RideCard key={ride.id} ride={ride} />)}
      </div>

      {!loading && data && totalPages > 1 && (
        <div className="pager">
          <button className="btn btn-outline btn-sm" disabled={!data.previous} onClick={() => goToPage(page - 1)}>← Previous</button>
          <span>Page {page} of {totalPages}</span>
          <button className="btn btn-outline btn-sm" disabled={!data.next} onClick={() => goToPage(page + 1)}>Next →</button>
        </div>
      )}
    </div>
  )
}
