import { useState } from 'react'
import Alert from './Alert'
import api, { errorMessage } from '../services/api'

/** Rate one person for one ride. Calls onDone() after a successful review. */
export default function ReviewForm({ item, onDone }) {
  const [rating, setRating] = useState(0)
  const [comment, setComment] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    if (!rating) { setError('Choose a star rating.'); return }
    setBusy(true)
    setError('')
    try {
      await api.post('/reviews/', {
        ride: item.ride,
        reviewed_user: item.reviewed_user.id,
        rating,
        comment,
      })
      onDone()
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card stack" onSubmit={submit}>
      <div>
        <strong>Rate {item.reviewed_user.full_name}</strong>
        <div className="meta"><span>{item.ride_summary}</span></div>
      </div>
      <Alert>{error}</Alert>
      <div className="star-input" role="radiogroup" aria-label="Rating">
        {[1, 2, 3, 4, 5].map((n) => (
          <button type="button" key={n} className={n <= rating ? 'on' : ''}
            onClick={() => setRating(n)} aria-label={`${n} star${n > 1 ? 's' : ''}`}>★</button>
        ))}
      </div>
      <div className="field">
        <label htmlFor={`c${item.ride}-${item.reviewed_user.id}`}>Comment (optional)</label>
        <textarea id={`c${item.ride}-${item.reviewed_user.id}`} rows="2" maxLength="1000"
          value={comment} onChange={(e) => setComment(e.target.value)} />
      </div>
      <button className="btn btn-primary btn-sm" disabled={busy}>{busy ? 'Saving…' : 'Submit review'}</button>
    </form>
  )
}
