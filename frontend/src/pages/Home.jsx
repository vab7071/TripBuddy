import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

export default function Home() {
  const navigate = useNavigate()
  const [form, setForm] = useState({ source: '', destination: '', date: '' })
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  function handleSearch(e) {
    e.preventDefault()
    const params = new URLSearchParams()
    Object.entries(form).forEach(([k, v]) => v.trim() && params.set(k, v.trim()))
    navigate(`/search?${params.toString()}`)
  }

  return (
    <>
      <section className="hero">
        <div className="container">
          <h1>Share the ride. <em>Split the cost.</em></h1>
          <p className="lead">
            TripBuddy connects drivers who have empty seats with passengers travelling the same way.
            Cheaper trips, fewer cars, better company.
          </p>
        </div>
      </section>

      <div className="container">
        <form className="search-box" onSubmit={handleSearch}>
          <div className="field">
            <label htmlFor="from">Leaving from</label>
            <input id="from" placeholder="e.g. Pune" value={form.source} onChange={set('source')} />
          </div>
          <div className="field">
            <label htmlFor="to">Going to</label>
            <input id="to" placeholder="e.g. Mumbai" value={form.destination} onChange={set('destination')} />
          </div>
          <div className="field">
            <label htmlFor="date">Date</label>
            <input id="date" type="date" value={form.date} onChange={set('date')} />
          </div>
          <button className="btn btn-primary" type="submit">Search rides</button>
        </form>

        <section className="section">
          <h2>Why TripBuddy?</h2>
          <div className="grid grid-3">
            <div className="card feature"><div className="icon">💸</div><h3>Affordable</h3><p>Pay only your share of the fuel and tolls instead of a full fare.</p></div>
            <div className="card feature"><div className="icon">🛡️</div><h3>Trusted</h3><p>Ratings and reviews on every journey, and phone numbers shared only after confirmation.</p></div>
            <div className="card feature"><div className="icon">🌱</div><h3>Greener</h3><p>More people per car means fewer vehicles on the road.</p></div>
          </div>
        </section>

        <section className="section">
          <h2>How it works</h2>
          <div className="grid grid-3 steps">
            <div className="step"><h3>Search</h3><p>Enter where you are going and pick a ride that suits you.</p></div>
            <div className="step"><h3>Request</h3><p>Ask for seats. The driver reviews and approves your request.</p></div>
            <div className="step"><h3>Travel and rate</h3><p>Share the journey, then rate each other.</p></div>
          </div>
        </section>

        <section className="cta">
          <h2>Driving somewhere with empty seats?</h2>
          <p>Publish your ride in under a minute and cover your costs.</p>
          <Link to="/publish" className="btn btn-primary">Offer a ride</Link>
        </section>
      </div>
    </>
  )
}
