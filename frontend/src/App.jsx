import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import Home from './pages/Home'
import Placeholder from './pages/Placeholder'
import Dashboard from './pages/Dashboard'
import DriverDashboard from './pages/DriverDashboard'
import Profile from './pages/Profile'
import Login from './pages/Login'
import MyBookings from './pages/MyBookings'
import PublishRide from './pages/PublishRide'
import Register from './pages/Register'
import RideDetail from './pages/RideDetail'
import Search from './pages/Search'

const guarded = (title) => (
  <ProtectedRoute><Placeholder title={title} /></ProtectedRoute>
)

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/search" element={<Search />} />
        <Route path="/rides/:id" element={<RideDetail />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/publish" element={<ProtectedRoute><PublishRide /></ProtectedRoute>} />
        <Route path="/bookings" element={<ProtectedRoute><MyBookings /></ProtectedRoute>} />
        <Route path="/driver" element={<ProtectedRoute><DriverDashboard /></ProtectedRoute>} />
        <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
        <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
        <Route path="*" element={<Placeholder title="Page not found" />} />
      </Route>
    </Routes>
  )
}
