#
# python -m pip install Flask
# python -m pip install pandas scikit-learn
# python -m pip list
# py -m venv .venv (create virtual environment)
# .\.venv\Scripts\Activate.ps1 (To Activate in powershell )
# python -m pip install -r requirements.txt (install listed  packages)
#
# To run the app in docker run  "docker compose up --build "
# To start again run "docker compose up"


#imports
from flask import Flask, render_template, request
from url_features import extract_url_features


#Create Flask Application
app = Flask(__name__)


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

    
        # Pass the submitted URL and extracted features to the result page.
        return render_template(
            "result.html",
            submitted_url=submitted_url,
            features=features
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



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)