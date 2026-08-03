# Campus Room Booking System

A small Flask + SQLite web app for booking shared campus spaces (discussion rooms,
seminar halls, project labs) with real conflict detection so two people can't
double-book the same room and time.

## Features
- User registration/login with hashed passwords (Werkzeug)
- Browse rooms and book a time slot
- Server-side overlap detection (`start < other_end AND other_start < end`)
- Users can view and cancel their own bookings
- Simple admin view to see and cancel any booking

## Making yourself an admin
After registering, promote a user manually:
```bash
sqlite3 booking.db "UPDATE users SET is_admin = 1 WHERE email = 'you@example.com';"
```

## Setup
```bash
python -m venv venv
source venv/bin/activate      # venv\Scripts\activate on Windows
pip install -r requirements.txt
python app.py
```
Visit http://127.0.0.1:5000

The SQLite database (`booking.db`) is created automatically on first run,
seeded with a handful of sample rooms.

## Project structure
```
app.py            # routes and request handling
models.py         # DB connection + schema + conflict-check query
templates/        # server-rendered HTML (Jinja2)
static/style.css  # plain CSS, no framework
```

## Why this is a good portfolio project
It's a full-stack CRUD app that isn't a to-do list: it has real state
(bookings that conflict with each other), authentication, and role-based
access (admin vs regular user) — the same shapes you'll build in an
internship, just scoped down.

## Possible extensions
- Email confirmation on booking
- Recurring bookings
- Calendar/week view instead of a table
- Waitlist when a room is fully booked
