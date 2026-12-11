#
# python -m pip install Flask
# python -m pip install pandas scikit-learn
# python -m pip list
# py -m venv .venv (create virtual environment)
# .\.venv\Scripts\Activate.ps1 (To Activate in powershell )
# python -m pip install -r requirements.txt (install listed  packages)

# shap to explain model behaviour
#python -m pip install shap  

#
# To run the app in docker run  "docker compose up --build "
# To start again run "docker compose up"
# To run the preparation script "python prepare_url_dataset.py"


# For all Testing
# docker compose exec web python -m tests.test_database
# docker compose exec web python -m tests.test_explanation
# docker compose exec web python -m tests.test_safety_guidance
# docker compose exec web python -m tests.test_prototype

#imports
from flask import Flask, render_template, request, redirect, url_for, flash, session 
from url_features import extract_url_features
from explain_prediction import create_explainer, explain_prediction
from safety_guidance import get_safety_guidance
from datetime import datetime
from pathlib import Path
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect
from urllib.parse import urlsplit, urlunsplit


import joblib
import pandas as pd
import os
import re
import mysql.connector
import json


#Create Flask Application
app = Flask(__name__)

# Secret key is loaded from environment variables.
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

# Protect session cookies.
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Protect POST forms against CSRF.
csrf = CSRFProtect(app)


# Location of the trained Random Forest model.
MODEL_PATH = Path(__file__).resolve().parent / "artifacts" / "phishtriage_model.joblib"

# Load the trained model when Flask starts.
model = joblib.load(MODEL_PATH)

# Initialise the SHAP explainer when Flask starts.
explainer = create_explainer(model)

# Feature names and order must match the training script.
FEATURE_COLUMNS = [
    "url_length",
    "hostname_length",
    "path_length",
    "query_length",
    "dot_count",
    "hyphen_count",
    "digit_count",
    "has_ip_address",
    "uses_https",
    "has_at_symbol",
    "subdomain_count",
    "has_punycode"
]


# Temporary storage for previous URL scans.
# History is cleared when the application restarts.
scan_history = []

@app.route("/")
def home():
    return render_template("index.html")


# User registration route.
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        # Retrieve information submitted by the user.
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Check that all fields are completed.
        if not all([full_name, email, password, confirm_password]):
            flash("Please complete all fields.", "error")
            return render_template("register.html")

        # Validate name and email lengths.
        if len(full_name) > 100 or len(email) > 255:
            flash("Name or email is too long.", "error")
            return render_template("register.html")

        # Perform basic email format validation.
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Please enter a valid email address.", "error")
            return render_template("register.html")

        # Validate password length.
        if not 8 <= len(password) <= 128:
            flash("Password must contain 8 to 128 characters.", "error")
            return render_template("register.html")

        # Check that both passwords match.
        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        # Generate a secure password hash.
        password_hash = generate_password_hash(password)

        connection = None
        cursor = None

        try:
            # Connect to the MySQL database.
            connection = get_db_connection()
            cursor = connection.cursor()

            # Insert the registered user using parameters.
            cursor.execute(
                """
                INSERT INTO users
                (full_name, email, password_hash)
                VALUES (%s, %s, %s)
                """,
                (full_name, email, password_hash)
            )

            # Save the new account.
            connection.commit()

            flash(
                "Account created successfully. Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:

            if connection is not None:
                connection.rollback()

            flash("An account with this email already exists.", "error")

        except mysql.connector.Error:

            if connection is not None:
                connection.rollback()

            app.logger.exception("Registration database error")

            flash("Registration is temporarily unavailable.", "error")

        finally:

            # Close database resources.
            if cursor is not None:
                cursor.close()

            if connection is not None:
                connection.close()

    return render_template("register.html")



# User login route.
@app.route("/login", methods=["GET", "POST"])
def login():

    # Redirect users who are already logged in.
    if session.get("user_id"):
        return redirect(url_for("home"))

    if request.method == "POST":

        # Retrieve submitted login details.
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        # Validate submitted information.
        if not email or not password:
            flash("Please enter your email and password.", "error")
            return render_template("login.html")

        if len(email) > 255 or len(password) > 128:
            flash("Invalid email or password.", "error")
            return render_template("login.html")

        connection = None
        cursor = None

        try:
            # Connect to the database.
            connection = get_db_connection()

            cursor = connection.cursor(dictionary=True)

            # Find the registered user.
            cursor.execute(
                """
                SELECT user_id, full_name, password_hash
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            # Verify the submitted password.
            if user and check_password_hash(
                user["password_hash"], password
            ):

                # Clear previous session information.
                session.clear()

                # Store authenticated user information.
                session["user_id"] = user["user_id"]
                session["full_name"] = user["full_name"]

                flash("Login successful.", "success")

                return redirect(url_for("home"))

            # Use a generic error message.
            flash("Invalid email or password.", "error")

        except mysql.connector.Error:

            app.logger.exception("Login database error")

            flash("Login is temporarily unavailable.", "error")

        finally:

            # Close database resources.
            if cursor is not None:
                cursor.close()

            if connection is not None:
                connection.close()

    return render_template("login.html")


# User logout route.
@app.route("/logout", methods=["POST"])
def logout():

    # Remove authenticated session information.
    session.clear()

    flash("You have been logged out.", "success")

    return redirect(url_for("home"))



# Save scan results for authenticated users only.
def save_scan_history(user_id, url, prediction, features):

    connection = None
    cursor = None

    try:

        # Remove potentially sensitive URL information
        # before saving the address in the database.
        parsed_url = urlsplit(
            url if "://" in url else "https://" + url
        )

        safe_url = urlunsplit((
            parsed_url.scheme,
            parsed_url.netloc.rsplit("@", 1)[-1],
            "",
            "",
            ""
        ))

        # Convert extracted features into JSON.
        features_json = json.dumps(features)

        # Connect to MySQL.
        connection = get_db_connection()
        cursor = connection.cursor()

        # Insert the scan under the authenticated user's ID.
        cursor.execute(
            """
            INSERT INTO scan_history
                (user_id, url, prediction, features_json)
            VALUES (%s, %s, %s, %s)
            """,
            (
                user_id,
                safe_url,
                prediction,
                features_json
            )
        )

        connection.commit()

        return True

    except (mysql.connector.Error, ValueError, TypeError):

        if connection is not None:
            connection.rollback()

        app.logger.exception("Unable to save scan history")

        return False

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


# URL scanning route.
# This route accepts information submitted using a POST form.
@app.route("/scan", methods=["POST"])
def scan():

    # Read the URL entered by the user in the form.
    # strip() removes unnecessary spaces at the beginning and end.
    submitted_url = request.form.get("url", "").strip()

    try:
        # Extract features from the submitted URL.
        # The function analyses the text without visiting the website.
        features = extract_url_features(submitted_url)

        # Convert extracted features into a DataFrame for the ML model.
        input_data = pd.DataFrame([features], columns=FEATURE_COLUMNS)

        # Predict the URL classification.
        prediction = model.predict(input_data)[0]

        # Convert the numerical prediction into a readable result.
        if prediction == 0:
            prediction_label = "Phishing"
        else:
            prediction_label = "Legitimate"

        # Generate safety advice based on the classification.
        guidance = get_safety_guidance(prediction_label)

        # Generate explanations for the ML prediction.
        try:
            explanations = explain_prediction(
                explainer,
                model,
                input_data
            )

        except Exception:
            # Keep URL classification working if explanation fails.
            app.logger.exception("Prediction explanation failed")
            explanations = []
       
        # Save scan history only for logged-in users.
        if session.get("user_id"):

            saved = save_scan_history(
                session["user_id"],
                submitted_url,
                prediction_label,
                features
            )

            if not saved:
                flash(
                    "Scan completed, but history could not be saved.",
                    "error"
                )

    
        # Pass the submitted URL and extracted features to the result page.
        return render_template(
            "result.html",
            submitted_url=submitted_url,
            features=features,
            prediction=prediction_label,
            explanations=explanations,
            guidance=guidance
        )

    except ValueError as error:
        # If the URL is invalid, display an error message.
        # This prevents invalid input from crashing the application.
        return render_template(
            "result.html",
            submitted_url=submitted_url,
            error=str(error),
            features=None
        ), 400


# Display personal scan history.
@app.route("/history")
def history():

    # Prevent guests from accessing scan history.
    if not session.get("user_id"):

        flash(
            "Please log in to view your scan history.",
            "error"
        )

        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:

        connection = get_db_connection()

        cursor = connection.cursor(dictionary=True)

        # Retrieve scans belonging to the current user.
        cursor.execute(
            """
            SELECT scan_id, url, prediction,
                   features_json, scan_time
            FROM scan_history
            WHERE user_id = %s
            ORDER BY scan_time DESC, scan_id DESC
            """,
            (session["user_id"],)
        )

        scans = cursor.fetchall()

        # Convert stored JSON back into dictionaries.
        for scan in scans:

            scan["features"] = json.loads(
                scan["features_json"]
            )

        return render_template(
            "history.html",
            scans=scans
        )

    except (mysql.connector.Error, ValueError, TypeError):

        app.logger.exception("Unable to retrieve scan history")

        flash(
            "Scan history is temporarily unavailable.",
            "error"
        )

        return redirect(url_for("home"))

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)