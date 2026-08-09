from flask import Flask, render_template, request, redirect, url_for, session
from models import db,User,Trek,Booking,Staff

app = Flask(__name__)
app.secret_key = "trek_secret_key"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///trekking.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():

    admin = User.query.filter_by(email="admin@trekking.com").first()

    if not admin:
        admin = User(
            name="Admin",
            email="admin@trekking.com",
            password="admin123",
            role="Admin"
        )

        db.session.add(admin)
        db.session.commit()

@app.after_request
def add_no_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and user.password == password:

            if user.status == "Blacklisted":
                return render_template("user_blacklisted.html")

            session["user_id"] = user.id
            session["role"] = user.role

            if user.role == "Admin":
                return redirect(url_for("admin_dashboard"))

            return redirect(url_for("dashboard"))

        staff = Staff.query.filter_by(email=email).first()

        if staff and staff.password == password:

            if staff.status == "Pending":
                return render_template("staff_pending.html")

            if staff.status == "Blacklisted":
                return render_template("staff_blacklisted.html")

            session["user_id"] = staff.id
            session["role"] = "Staff"

            return redirect(url_for("staff_dashboard"))

    return render_template("login.html")
@app.route("/register_choice")
def register_choice():
    return render_template("register_choice.html")

@app.route("/register",methods = ["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        new_user = User(name = name, email = email, password = password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("home"))
    return render_template("register.html")

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") == "Admin":
        return redirect(url_for("admin_dashboard"))

    return render_template("dashboard.html")

@app.route("/add_trek", methods=["GET", "POST"])
def add_trek():
    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    if request.method == "POST":

        trek_name = request.form["trek_name"]
        location = request.form["location"]
        difficulty = request.form["difficulty"]
        duration = request.form["duration"]
        available_slots = request.form["available_slots"]
        status = request.form["status"]
        start_date = request.form["start_date"]
        end_date = request.form["end_date"]

        new_trek = Trek(
            trek_name=trek_name,
            location=location,
            difficulty=difficulty,
            duration=duration,
            available_slots=available_slots,
            status=status,
            start_date=start_date,
            end_date=end_date
        )

        db.session.add(new_trek)
        db.session.commit()

        return redirect(url_for("admin_treks"))

    return render_template("add_trek.html")

@app.route("/treks")
def treks():

    if "user_id" not in session:
        return redirect(url_for("home"))

    search = request.args.get("search", "")
    difficulty = request.args.get("difficulty", "")
    status = request.args.get("status", "")

    query = Trek.query

    if search:
        query = query.filter(
            (Trek.trek_name.ilike(f"%{search}%")) |
            (Trek.location.ilike(f"%{search}%"))
        )

    if difficulty:
        query = query.filter_by(difficulty=difficulty)

    if status:
        query = query.filter_by(status=status)

    all_treks = query.all()

    user_bookings = Booking.query.filter_by(
        user_id=session["user_id"]
    ).all()

    booked_trek_ids = [booking.trek_id for booking in user_bookings]

    return render_template("treks.html",treks=all_treks,booked_trek_ids=booked_trek_ids)

@app.route("/book/<int:trek_id>")
def book_trek(trek_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    trek = Trek.query.get_or_404(trek_id)

    existing_booking = Booking.query.filter_by(
        user_id=session["user_id"],
        trek_id=trek.id,
        status="Booked"
    ).first()

    if existing_booking:
        return "You have already booked this trek."

    if trek.status != "Open":
        return render_template(
        "trek_unavailable.html",
        message="This trek is currently closed for booking."
        )

    if trek.available_slots <= 0:
        return render_template(
        "trek_unavailable.html",
        message="Sorry, this trek is currently full."
        )

    booking = Booking(
        user_id=session["user_id"],
        trek_id=trek.id,
        booking_date="2026-08-07",
        status="Booked"
    )

    trek.available_slots -= 1

    db.session.add(booking)
    db.session.commit()

    return redirect(url_for("treks"))
@app.route("/my_bookings")
def my_bookings():

    if "user_id" not in session:
        return redirect(url_for("home"))

    user_bookings = Booking.query.filter_by(
        user_id=session["user_id"]
    ).all()

    return render_template("my_bookings.html", bookings=user_bookings)

@app.route("/cancel_booking/<int:booking_id>")
def cancel_booking(booking_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    booking = Booking.query.get_or_404(booking_id)

    if booking.user_id != session["user_id"]:
        return "You are not allowed to cancel this booking."

    if booking.status == "Booked":

        booking.status = "Cancelled"

        trek = Trek.query.get(booking.trek_id)

        if trek:
            trek.available_slots += 1

        db.session.commit()

    return redirect(url_for("my_bookings"))

@app.route("/admin_dashboard")
def admin_dashboard():

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    return render_template("admin_dashboard.html")

@app.route("/admin/treks")
def admin_treks():

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    treks = Trek.query.all()

    staff_members = Staff.query.filter_by(status="Approved").all()

    return render_template("admin_treks.html",treks=treks,staff_members=staff_members)

@app.route("/admin/delete_trek/<int:trek_id>")
def delete_trek(trek_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    trek = Trek.query.get_or_404(trek_id)

    db.session.delete(trek)
    db.session.commit()

    return redirect(url_for("admin_treks"))

@app.route("/admin/edit_trek/<int:trek_id>", methods=["GET", "POST"])
def edit_trek(trek_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    trek = Trek.query.get_or_404(trek_id)

    if request.method == "POST":

        trek.trek_name = request.form["trek_name"]
        trek.location = request.form["location"]
        trek.difficulty = request.form["difficulty"]
        trek.duration = request.form["duration"]
        trek.available_slots = request.form["available_slots"]
        trek.status = request.form["status"]
        trek.start_date = request.form["start_date"]
        trek.end_date = request.form["end_date"]

        db.session.commit()

        return redirect(url_for("admin_treks"))

    return render_template("edit_trek.html", trek=trek)

@app.route("/admin/users")
def admin_users():

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    search = request.args.get("search", "")

    if search:
        users = User.query.filter(
            User.role != "Admin",
            (User.name.ilike(f"%{search}%")) |
            (User.id == search)
        ).all()
    else:
        users = User.query.filter(User.role != "Admin").all()
    return render_template("admin_users.html", users=users)

@app.route("/admin/staff")
def admin_staff():

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    staff_members = Staff.query.filter(Staff.status.in_(["Approved", "Blacklisted"])).all()

    pending_staff = Staff.query.filter_by(status="Pending").all()

    return render_template("admin_staff.html",treks=treks,pending_staff=pending_staff,staff_members=staff_members)

@app.route("/admin/approve_staff/<int:staff_id>")
def approve_staff(staff_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    staff = Staff.query.get_or_404(staff_id)

    staff.status = "Approved"

    db.session.commit()

    return redirect(url_for("admin_staff"))

@app.route("/admin/blacklist_staff/<int:staff_id>")
def blacklist_staff(staff_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    staff = Staff.query.get_or_404(staff_id)

    staff.status = "Blacklisted"

    db.session.commit()

    return redirect(url_for("admin_staff"))

@app.route("/admin/unblacklist_staff/<int:staff_id>")
def unblacklist_staff(staff_id):
    staff = Staff.query.get_or_404(staff_id)

    staff.status = "Approved"
    db.session.commit()

    return redirect(url_for("admin_staff"))

@app.route("/admin/blacklist_user/<int:user_id>")
def blacklist_user(user_id):
    user = User.query.get_or_404(user_id)

    user.status = "Blacklisted"
    db.session.commit()

    return redirect(url_for("admin_users"))

@app.route("/admin/unblacklist_user/<int:user_id>")
def unblacklist_user(user_id):
    user = User.query.get_or_404(user_id)

    user.status = "Active"
    db.session.commit()

    return redirect(url_for("admin_users"))

@app.route("/staff_register", methods=["GET", "POST"])
def staff_register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        contact = request.form["contact"]

        new_staff = Staff(
            name=name,
            email=email,
            password=password,
            contact=contact,
            status = "Pending"
        )

        db.session.add(new_staff)
        db.session.commit()

        return redirect(url_for("home"))

    return render_template("staff_register.html")

@app.route("/staff_dashboard")
def staff_dashboard():

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Staff":
        return "Access Denied"

    staff = Staff.query.get_or_404(session["user_id"])

    assigned_treks = Trek.query.filter_by(
        assigned_staff_id=staff.id
    ).all()

    return render_template("staff_dashboard.html", staff=staff, assigned_treks=assigned_treks)

@app.route("/staff/update_trek/<int:trek_id>", methods=["POST"])
def staff_update_trek(trek_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Staff":
        return "Access Denied"

    trek = Trek.query.get_or_404(trek_id)

    if trek.assigned_staff_id != session["user_id"]:
        return "Access Denied"

    trek.available_slots = int(request.form["available_slots"])
    trek.status = request.form["status"]

    db.session.commit()

    return redirect(url_for("staff_dashboard"))

@app.route("/admin/assign_staff/<int:trek_id>", methods=["POST"])
def assign_staff(trek_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Admin":
        return "Access Denied"

    trek = Trek.query.get_or_404(trek_id)

    staff_id = request.form["staff_id"]

    trek.assigned_staff_id = int(staff_id)

    db.session.commit()

    return redirect(url_for("admin_treks"))

@app.route("/staff/trekkers/<int:trek_id>")
def staff_trekkers(trek_id):

    if "user_id" not in session:
        return redirect(url_for("home"))

    if session.get("role") != "Staff":
        return "Access Denied"

    trek = Trek.query.get_or_404(trek_id)

    # Staff can only view trekkers for their assigned trek
    if trek.assigned_staff_id != session["user_id"]:
        return "Access Denied"

    bookings = Booking.query.filter_by(
        trek_id=trek.id,
        status="Booked"
    ).all()

    users = []

    for booking in bookings:
        user = User.query.get(booking.user_id)

        if user:
            users.append(user)

    return render_template("staff_trekkers.html",trek=trek,users=users)

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)