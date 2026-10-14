#
# python -m pip install Flask
# python -m pip install pandas scikit-learn
# python -m pip list
# py -m venv .venv (create virtual environment)
# .\.venv\Scripts\Activate.ps1 (To Activate in powershell )
# python -m pip install -r requirements.txt (install listed  packages)
#
# To run the app in docked run  "docker compose up --build "
# To start again run "docker compose up"



from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)