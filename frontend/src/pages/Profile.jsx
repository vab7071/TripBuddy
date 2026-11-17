import { useState } from 'react'
import Alert from '../components/Alert'
import FormField from '../components/FormField'
import { useAuth } from '../context/AuthContext'
import api, { errorMessage } from '../services/api'
import { initials } from '../services/format'

export default function Profile() {
  const { user, setUser } = useAuth()
  const [form, setForm] = useState({ full_name: user.full_name, phone_number: user.phone_number })
  const [photo, setPhoto] = useState(null)
  const [errors, setErrors] = useState({})
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  const [pw, setPw] = useState({ old_password: '', new_password: '' })
  const [pwErrors, setPwErrors] = useState({})
  const [pwMsg, setPwMsg] = useState('')
  const [pwBusy, setPwBusy] = useState(false)

  async function saveProfile(e) {
    e.preventDefault()
    setMsg(''); setErr(''); setErrors({})
    const fe = {}
    if (form.full_name.trim().length < 2) fe.full_name = 'Enter your full name.'
    if (!/^\+?[0-9]{10,15}$/.test(form.phone_number.trim())) fe.phone_number = 'Enter 10 to 15 digits.'
    if (Object.keys(fe).length) { setErrors(fe); return }
    setBusy(true)
    try {
      const body = new FormData()
      body.append('full_name', form.full_name.trim())
      body.append('phone_number', form.phone_number.trim())
      if (photo) body.append('profile_image', photo)
      const { data } = await api.patch('/users/me/', body)
      setUser(data)
      setPhoto(null)
      setMsg('Profile updated.')
    } catch (ex) {
      const d = ex.response?.data
      if (d && typeof d === 'object' && !d.detail) {
        const mapped = {}
        Object.entries(d).forEach(([k, v]) => { mapped[k] = Array.isArray(v) ? v[0] : String(v) })
        setErrors(mapped)
      } else setErr(errorMessage(ex))
    } finally { setBusy(false) }
  }

  async function changePassword(e) {
    e.preventDefault()
    setPwMsg(''); setPwErrors({})
    if (!pw.old_password) { setPwErrors({ old_password: 'Enter your current password.' }); return }
    if (pw.new_password.length < 8) { setPwErrors({ new_password: 'Use at least 8 characters.' }); return }
    setPwBusy(true)
    try {
      await api.post('/users/me/change-password/', pw)
      setPw({ old_password: '', new_password: '' })
      setPwMsg('Password changed.')
    } catch (ex) {
      const d = ex.response?.data
      if (d && typeof d === 'object' && !d.detail) {
        const mapped = {}
        Object.entries(d).forEach(([k, v]) => { mapped[k] = Array.isArray(v) ? v[0] : String(v) })
        setPwErrors(mapped)
      } else setPwErrors({ old_password: errorMessage(ex) })
    } finally { setPwBusy(false) }
  }

  return (
    <div className="container page">
      <h1 className="page-title">My profile</h1>
      <p className="page-sub">Keep your details up to date.</p>

      <div className="detail-grid">
        <form className="card stack" onSubmit={saveProfile} noValidate>
          <div className="row">
            {user.profile_image
              ? <img className="avatar-lg" src={user.profile_image} alt="Profile" />
              : <div className="avatar-lg">{initials(user.full_name)}</div>}
            <div className="field">
              <label htmlFor="photo">Profile photo</label>
              <input id="photo" type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files[0] || null)} />
              <span className="hint">Max 2 MB.</span>
            </div>
          </div>
          <Alert type="success">{msg}</Alert>
          <Alert>{err}</Alert>
          <FormField label="Full name" name="full_name" value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })} error={errors.full_name} />
          <FormField label="Email" name="email" value={user.email} disabled hint="Email cannot be changed." />
          <FormField label="Phone number" name="phone_number" type="tel" value={form.phone_number}
            onChange={(e) => setForm({ ...form, phone_number: e.target.value })} error={errors.phone_number}
            hint="Shared only after a booking is confirmed." />
          <FormField label="" name="profile_image_error" type="hidden" error={errors.profile_image} />
          <button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : 'Save changes'}</button>
        </form>

        <form className="card stack" onSubmit={changePassword} noValidate>
          <h2 style={{ marginBottom: 0 }}>Change password</h2>
          <Alert type="success">{pwMsg}</Alert>
          <FormField label="Current password" name="old_password" type="password" autoComplete="current-password"
            value={pw.old_password} onChange={(e) => setPw({ ...pw, old_password: e.target.value })} error={pwErrors.old_password} />
          <FormField label="New password" name="new_password" type="password" autoComplete="new-password"
            value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} error={pwErrors.new_password} />
          <button className="btn btn-outline" disabled={pwBusy}>{pwBusy ? 'Updating…' : 'Update password'}</button>
        </form>
      </div>
    </div>
  )
}
