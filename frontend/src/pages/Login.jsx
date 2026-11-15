import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import Alert from '../components/Alert'
import FormField from '../components/FormField'
import { useAuth } from '../context/AuthContext'
import { errorMessage } from '../services/api'

export default function Login() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = location.state?.from || '/'

  const [form, setForm] = useState({ email: '', password: '' })
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to={from} replace />

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  function validate() {
    const e = {}
    if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) e.email = 'Enter a valid email address.'
    if (!form.password) e.password = 'Enter your password.'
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
      await login(form.email.trim(), form.password)
      navigate(from, { replace: true })
    } catch (err) {
      setServerError(
        err.response?.status === 401 ? 'Incorrect email or password.' : errorMessage(err),
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container page">
      <div className="auth-wrap">
        <h1 className="page-title">Welcome back</h1>
        <p className="page-sub">Log in to book or offer rides.</p>
        <form className="card stack" onSubmit={handleSubmit} noValidate>
          <Alert>{serverError}</Alert>
          <FormField label="Email" name="email" type="email" autoComplete="email"
            value={form.email} onChange={set('email')} error={errors.email} />
          <FormField label="Password" name="password" type="password" autoComplete="current-password"
            value={form.password} onChange={set('password')} error={errors.password} />
          <button className="btn btn-primary btn-block" disabled={busy}>
            {busy ? 'Logging in…' : 'Log in'}
          </button>
        </form>
        <p className="auth-foot">New here? <Link to="/register">Create an account</Link></p>
      </div>
    </div>
  )
}
