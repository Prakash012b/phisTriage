# phisTriage

## Project overview

PhishTriage is a final-year BSc Computing project exploring an explainable machine-learning approach to phishing URL detection.

The aim is to help non-technical users assess suspicious URLs, understand the indicators behind a prediction, and receive practical guidance on what to do next.

## Planned technologies

Python and Flask

HTML, CSS, Bootstrap and JavaScript

pandas, NumPy and scikit-learn

SQLite for local application data when needed

Git and GitHub for version control

Planned development stages

Build the basic web application.

Implement URL feature extraction.

Train and evaluate machine-learning models.

Explain predictions in understandable language.

Add practical response guidance.

Test and evaluate the completed application.

Project status

Initial setup and development.



## Model Integration

The trained Random Forest model is used by the Flask application to classify submitted URLs.

The model is stored locally as:

artifacts/phishtriage_model.joblib

The binary model file is excluded from GitHub under the current repository configuration.

# To recreate the model:

- Install the project dependencies.

- Obtain the original dataset and place it in the required data directory.

- Run python prepare_url_dataset.py.

- Run python train_models.py.

- Confirm that the trained model exists in the artifacts directory.

- Run docker compose up --build.

The Docker configuration includes the required trained model files while excluding the training datasets.

The model uses 12 URL-based features and returns a phishing or legitimate classification. Predictions should not be interpreted as guarantees of website safety.