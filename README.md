# TripBuddy

A ride-sharing web application that connects drivers who have empty seats with passengers travelling the same way.
Built as an MCA major project.

**Stack:** React (Vite) · Django REST Framework · PostgreSQL (Docker) · JWT authentication

## Features

- Registration, login, logout, token refresh (JWT with refresh-token blacklist)
- Publish, edit, cancel and complete rides
- Search rides by source, destination, date, price and seats, with sorting and pagination
- Seat requests with driver approval or rejection
- Concurrency-safe seat management (row locking prevents overbooking)
- Cancellation rules (confirmed bookings cannot be cancelled within 2 hours of departure)
- Ratings and reviews between drivers and confirmed passengers on completed rides
- Phone numbers shared only after a booking is confirmed
- Passenger dashboard, driver dashboard, profile and password management
- Django Admin for users, rides, bookings and reviews, plus a staff-only statistics API

## Project structure

```
TripBuddy/
├── backend/             Django project (config, users, rides, bookings, reviews)
├── frontend/            React application (Vite)
├── docker-compose.yml   PostgreSQL container
└── README.md
```

## Prerequisites

Python 3.11+, Node.js 18+, Docker Desktop, Git.

## Setup

### 1. Database

```bash
cp .env.example .env          # then edit .env and set a strong POSTGRES_PASSWORD
docker compose up -d
docker compose ps             # wait until the status is "healthy"
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # set DJANGO_SECRET_KEY and the same POSTGRES_PASSWORD
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo    # optional demo data
python manage.py runserver
```

API: http://127.0.0.1:8000/api/ · Admin: http://127.0.0.1:8000/admin/

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173 (the dev server proxies `/api` to Django).

## Demo accounts

`python manage.py seed_demo` creates demo users. All share the password `Demo!Trip#2026`:

- Driver: `rohan.mehta@demo.tripbuddy.test`
- Passenger: `sneha.kulkarni@demo.tripbuddy.test`

The command is repeatable and only touches `@demo.tripbuddy.test` users.

## Tests

```bash
cd backend
python manage.py test          # 117 automated tests
```

Includes a concurrency test in which six threads compete for two seats and exactly two succeed.

## API overview

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/register/`, `login/`, `refresh/`, `logout/` |
| Profile | `GET/PATCH /api/users/me/`, `POST /api/users/me/change-password/` |
| Rides | `GET/POST /api/rides/`, `GET/PATCH /api/rides/{id}/`, `GET /api/rides/mine/`, `POST /api/rides/{id}/cancel/`, `complete/` |
| Bookings | `GET/POST /api/bookings/`, `GET /api/bookings/incoming/`, `POST /api/bookings/{id}/approve/`, `reject/`, `cancel/` |
| Reviews | `GET/POST /api/reviews/`, `GET /api/reviews/mine/`, `GET /api/reviews/pending/` |
| Admin | `GET /api/stats/` (staff only) |

## Security notes

- Secrets live in `.env` files that are never committed.
- Passwords are hashed and validated by Django's validators.
- Every endpoint requires authentication unless deliberately made public.
- Object-level permissions: only the driver manages a ride, only the passenger cancels their booking.
