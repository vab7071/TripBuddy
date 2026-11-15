import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import Alert from '../components/Alert'
import FormField from '../components/FormField'
import { useAuth } from '../context/AuthContext'
import { errorMessage } from '../services/api'

const EMPTY = { full_name: '', email: '', phone_number: '', password: '', password_confirm: '' }

export default function Register() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState(EMPTY)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  function validate() {
    const e = {}
    if (form.full_name.trim().length < 2) e.full_name = 'Enter your full name.'
    if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) e.email = 'Enter a valid email address.'
    if (!/^\+?[0-9]{10,15}$/.test(form.phone_number.trim())) e.phone_number = 'Enter 10 to 15 digits (optional leading +).'
    if (form.password.length < 8) e.password = 'Use at least 8 characters.'
    if (form.password !== form.password_confirm) e.password_confirm = 'Passwords do not match.'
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
      await register({
        ...form,
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        phone_number: form.phone_number.trim(),
      })
      navigate('/', { replace: true })
    } catch (err) {
      const data = err.response?.data
      if (data && typeof data === 'object' && !data.detail) {
        // Show each server message under its own field.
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
      <div className="auth-wrap">
        <h1 className="page-title">Create your account</h1>
        <p className="page-sub">One account for both offering and booking rides.</p>
        <form className="card stack" onSubmit={handleSubmit} noValidate>
          <Alert>{serverError}</Alert>
          <FormField label="Full name" name="full_name" autoComplete="name"
            value={form.full_name} onChange={set('full_name')} error={errors.full_name} />
          <FormField label="Email" name="email" type="email" autoComplete="email"
            value={form.email} onChange={set('email')} error={errors.email} />
          <FormField label="Phone number" name="phone_number" type="tel" autoComplete="tel"
            hint="Shared with the other person only after a booking is confirmed."
            value={form.phone_number} onChange={set('phone_number')} error={errors.phone_number} />
          <FormField label="Password" name="password" type="password" autoComplete="new-password"
            hint="At least 8 characters. Avoid common passwords or ones similar to your email."
            value={form.password} onChange={set('password')} error={errors.password} />
          <FormField label="Confirm password" name="password_confirm" type="password" autoComplete="new-password"
            value={form.password_confirm} onChange={set('password_confirm')} error={errors.password_confirm} />
          <button className="btn btn-primary btn-block" disabled={busy}>
            {busy ? 'Creating account…' : 'Sign up'}
          </button>
        </form>
        <p className="auth-foot">Already registered? <Link to="/login">Log in</Link></p>
      </div>
    </div>
  )
}
