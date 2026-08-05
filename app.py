from flask import Flask, render_template, request, redirect, url_for
from models import db,User

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///trekking.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    db.create_all()


@app.route("/",methods=["GET","POST"])
def home():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if (user and user.password == password):
            return redirect(url_for("dashboard"))
    return render_template("login.html")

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
    return "<h1>Login Successful :)</h1>"
if __name__ == "__main__":
    app.run(debug=True)