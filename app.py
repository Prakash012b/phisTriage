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


#imports
from flask import Flask, render_template, request
from url_features import extract_url_features
from explain_prediction import create_explainer, explain_prediction
from safety_guidance import get_safety_guidance
from datetime import datetime
from pathlib import Path
import joblib
import pandas as pd

#Create Flask Application
app = Flask(__name__)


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
       
        # Add the successful scan to the history list.
        scan_history.append({
            "url": submitted_url,
            "prediction": prediction_label,
            "features": features,
            "scan_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    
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


# Display the history of previous URL scans
@app.route("/history")
def history():
    return render_template(
        "history.html",
        scans=scan_history
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)