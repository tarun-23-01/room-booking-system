from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

from models import init_db, get_db, has_conflict

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-this-in-production"

DATE_FORMAT = "%Y-%m-%dT%H:%M"


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Admin access only.", "error")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not name or not email or len(password) < 6:
            flash("Please fill all fields. Password must be 6+ characters.", "error")
            return redirect(url_for("register"))

        with get_db() as db:
            existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if existing:
                flash("An account with that email already exists.", "error")
                return redirect(url_for("register"))

            db.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password)),
            )
        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["is_admin"] = bool(user["is_admin"])
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as db:
        rooms = db.execute("SELECT * FROM rooms ORDER BY name").fetchall()
        my_bookings = db.execute(
            """
            SELECT bookings.*, rooms.name AS room_name
            FROM bookings JOIN rooms ON bookings.room_id = rooms.id
            WHERE bookings.user_id = ?
            ORDER BY start_time
            """,
            (session["user_id"],),
        ).fetchall()
    return render_template("dashboard.html", rooms=rooms, bookings=my_bookings)


@app.route("/book/<int:room_id>", methods=["GET", "POST"])
@login_required
def book(room_id):
    with get_db() as db:
        room = db.execute("SELECT * FROM rooms WHERE id = ?", (room_id,)).fetchone()
        if not room:
            flash("Room not found.", "error")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            start_raw = request.form["start_time"]
            end_raw = request.form["end_time"]
            purpose = request.form.get("purpose", "").strip()

            try:
                start_dt = datetime.strptime(start_raw, DATE_FORMAT)
                end_dt = datetime.strptime(end_raw, DATE_FORMAT)
            except ValueError:
                flash("Invalid date/time format.", "error")
                return redirect(url_for("book", room_id=room_id))

            if end_dt <= start_dt:
                flash("End time must be after start time.", "error")
                return redirect(url_for("book", room_id=room_id))

            if start_dt < datetime.now():
                flash("You can't book a slot in the past.", "error")
                return redirect(url_for("book", room_id=room_id))

            if has_conflict(db, room_id, start_raw, end_raw):
                flash("That slot overlaps with an existing booking. Try another time.", "error")
                return redirect(url_for("book", room_id=room_id))

            db.execute(
                """INSERT INTO bookings (room_id, user_id, start_time, end_time, purpose)
                   VALUES (?, ?, ?, ?, ?)""",
                (room_id, session["user_id"], start_raw, end_raw, purpose),
            )
            flash(f"Booked {room['name']} successfully.", "success")
            return redirect(url_for("dashboard"))

        existing_bookings = db.execute(
            "SELECT * FROM bookings WHERE room_id = ? AND start_time >= ? ORDER BY start_time",
            (room_id, datetime.now().strftime(DATE_FORMAT)),
        ).fetchall()

    return render_template("book.html", room=room, existing_bookings=existing_bookings)


@app.route("/cancel/<int:booking_id>", methods=["POST"])
@login_required
def cancel(booking_id):
    with get_db() as db:
        booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
        if not booking or (booking["user_id"] != session["user_id"] and not session.get("is_admin")):
            flash("You can't cancel this booking.", "error")
            return redirect(url_for("dashboard"))
        db.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    flash("Booking cancelled.", "success")
    return redirect(url_for("dashboard"))


@app.route("/admin")
@login_required
@admin_required
def admin_panel():
    with get_db() as db:
        bookings = db.execute(
            """
            SELECT bookings.*, rooms.name AS room_name, users.name AS user_name, users.email
            FROM bookings
            JOIN rooms ON bookings.room_id = rooms.id
            JOIN users ON bookings.user_id = users.id
            ORDER BY start_time
            """
        ).fetchall()
    return render_template("admin.html", bookings=bookings)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
