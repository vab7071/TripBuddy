import { Link } from 'react-router-dom'

export default function Footer() {
  return (
    <footer className="footer">
      <div className="container row spread">
        <span>© {new Date().getFullYear()} TripBuddy · MCA Major Project</span>
        <span className="row">
          <Link to="/search">Find a ride</Link>
          <Link to="/publish">Offer a ride</Link>
        </span>
      </div>
    </footer>
  )
}
