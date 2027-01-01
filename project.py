
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
from getpass import getpass
import mysql.connector
import os
import secrets

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)

# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not phone:
            flash("Please fill all required fields.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                """INSERT INTO users
                (name, email, phone, password, role)
                VALUES (%s, %s, %s, %s, %s)""",
                (name, email, phone, hashed_password, "patient")
            )

            connection.commit()

            flash("Registration successful! Please login.", "success")

            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:
            connection.rollback()
            flash("Email already registered.", "error")
            return redirect(url_for("register"))

        finally:
            cursor.close()
            connection.close()

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


# Dashboard
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        name=session["name"]
    )

# View Profile
@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """SELECT id, name, email, phone, role, created_at
           FROM users WHERE id = %s""",
        (session["user_id"],)
    )

    user = cursor.fetchone()

    cursor.close()
    connection.close()

    if not user:
        session.clear()
        return redirect(url_for("login"))

    return render_template("profile.html", user=user)


# Edit Profile
@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            phone = request.form.get("phone", "").strip()

            if not name or not email or not phone:
                flash("All fields are required.", "error")
                return redirect(url_for("edit_profile"))

            if not phone.isdigit() or len(phone) != 10:
                flash("Enter a valid 10-digit phone number.", "error")
                return redirect(url_for("edit_profile"))

            cursor.execute(
                """UPDATE users
                   SET name = %s, email = %s, phone = %s
                   WHERE id = %s""",
                (name, email, phone, session["user_id"])
            )

            connection.commit()
            session["name"] = name

            flash("Profile updated successfully!", "success")

            return redirect(url_for("profile"))

        cursor.execute(
            """SELECT name, email, phone FROM users
               WHERE id = %s""",
            (session["user_id"],)
        )

        user = cursor.fetchone()

        if not user:
            session.clear()
            return redirect(url_for("login"))

        return render_template("edit_profile.html", user=user)

    except mysql.connector.IntegrityError:

        connection.rollback()
        flash("Email already exists.", "error")

        return redirect(url_for("edit_profile"))

    finally:

        cursor.close()
        connection.close()


# Delete Account
@app.route("/delete_account", methods=["POST"])
def delete_account():

    if "user_id" not in session:
        return redirect(url_for("login"))

    password = request.form.get("password", "")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            "SELECT password FROM users WHERE id = %s",
            (session["user_id"],)
        )

        user = cursor.fetchone()

        if not user or not check_password_hash(
            user["password"], password
        ):
            flash("Incorrect password.", "error")
            return redirect(url_for("profile"))

        cursor.execute(
            "DELETE FROM users WHERE id = %s",
            (session["user_id"],)
        )

        connection.commit()

    finally:

        cursor.close()
        connection.close()

    session.clear()

    flash("Your account has been deleted successfully.", "success")

    return redirect(url_for("login"))


# Logout
@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return render_template("logout.html")


if __name__ == "__main__":

    if "MYSQL_PASSWORD" not in os.environ:
        os.environ["MYSQL_PASSWORD"] = getpass(
            "Enter MySQL password: "
        )

    app.run(debug=True, use_reloader=False)
