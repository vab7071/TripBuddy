import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()
  const close = () => setOpen(false)

  async function handleLogout() {
    close()
    await logout()
    navigate('/')
  }

  return (
    <header className="navbar">
      <div className="container nav-inner">
        <Link to="/" className="brand" onClick={close}>Trip<span>Buddy</span></Link>
        <button className="nav-toggle" aria-label="Toggle menu" onClick={() => setOpen((o) => !o)}>
          {open ? '✕' : '☰'}
        </button>
        <nav className={`nav-links ${open ? 'open' : ''}`}>
          <NavLink to="/search" onClick={close}>Find a ride</NavLink>
          {user ? (
            <>
              <NavLink to="/publish" onClick={close}>Offer a ride</NavLink>
              <NavLink to="/bookings" onClick={close}>My bookings</NavLink>
              <NavLink to="/driver" onClick={close}>Driver</NavLink>
              <NavLink to="/dashboard" onClick={close}>Dashboard</NavLink>
              <NavLink to="/profile" onClick={close}>Profile</NavLink>
              <span className="nav-user">Hi, {user.full_name.split(' ')[0]}</span>
              <button className="link" onClick={handleLogout}>Log out</button>
            </>
          ) : (
            <>
              <NavLink to="/login" onClick={close}>Log in</NavLink>
              <Link to="/register" className="btn btn-primary btn-sm" onClick={close}>Sign up</Link>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}
