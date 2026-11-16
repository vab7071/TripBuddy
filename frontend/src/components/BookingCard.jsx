import { Link } from 'react-router-dom'
import { formatDateTime, formatPrice } from '../services/format'

/**
 * One booking. `role` is 'passenger' (My bookings) or 'driver' (incoming requests).
 * The parent supplies the action buttons through `actions`.
 */
export default function BookingCard({ booking, role = 'passenger', actions }) {
  const { ride } = booking
  return (
    <div className="card item">
      <div>
        <div className="row">
          <Link to={`/rides/${ride.id}`} className="route" style={{ textDecoration: 'none' }}>
            {ride.source}<span className="arrow">→</span>{ride.destination}
          </Link>
          <span className={`badge badge-${booking.booking_status}`}>{booking.booking_status}</span>
        </div>
        <div className="meta">
          <span>🗓 {formatDateTime(ride.departure_datetime)}</span>
          <span>💺 {booking.seats_requested} seat{booking.seats_requested === 1 ? '' : 's'}</span>
          <span>💰 {formatPrice(booking.total_price)}</span>
        </div>
        <div className="meta">
          {role === 'passenger'
            ? <span>👤 Driver: {ride.driver.full_name}</span>
            : <span>👤 Passenger: {booking.passenger.full_name}</span>}
          <span>🚗 {ride.vehicle_details}</span>
        </div>
        {role === 'passenger' && booking.driver_phone && (
          <span className="contact">📞 Driver's phone: {booking.driver_phone}</span>
        )}
        {role === 'driver' && booking.passenger_phone && (
          <span className="contact">📞 Passenger's phone: {booking.passenger_phone}</span>
        )}
      </div>
      <div className="item-actions">{actions}</div>
    </div>
  )
}
