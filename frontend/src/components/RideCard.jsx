import { Link } from 'react-router-dom'
import { formatDateTime, formatPrice, ratingText } from '../services/format'

export default function RideCard({ ride }) {
  return (
    <Link to={`/rides/${ride.id}`} className="card ride-card">
      <div>
        <div className="route">
          {ride.source}<span className="arrow">→</span>{ride.destination}
        </div>
        <div className="meta">
          <span>🗓 {formatDateTime(ride.departure_datetime)}</span>
          <span>💺 {ride.available_seats} seat{ride.available_seats === 1 ? '' : 's'} left</span>
          <span>🚗 {ride.vehicle_details}</span>
        </div>
        <div className="meta">
          <span>👤 {ride.driver.full_name}</span>
          <span className="stars">{ratingText(ride.driver.rating)}</span>
        </div>
      </div>
      <div className="price">{formatPrice(ride.price_per_seat)}<small>per seat</small></div>
    </Link>
  )
}
