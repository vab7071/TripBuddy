import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import Home from './pages/Home'
import Placeholder from './pages/Placeholder'
import Login from './pages/Login'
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
        <Route path="/publish" element={guarded('Offer a ride')} />
        <Route path="/bookings" element={guarded('My bookings')} />
        <Route path="/driver" element={guarded('Driver dashboard')} />
        <Route path="/dashboard" element={guarded('Passenger dashboard')} />
        <Route path="/profile" element={guarded('My profile')} />
        <Route path="*" element={<Placeholder title="Page not found" />} />
      </Route>
    </Routes>
  )
}
