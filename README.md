# phisTriage

## Project overview

PhishTriage is a final-year BSc Computing project exploring an explainable machine-learning approach to phishing URL detection.

The aim is to help non-technical users assess suspicious URLs, understand the indicators behind a prediction, and receive practical guidance on what to do next.

# Technologies Used

Python and Flask

HTML, CSS and JavaScript

Scikit-learn and SHAP

MySQL

Docker and Docker Compose

# How to Run the Project

# 1. Prerequisites

 Install Docker Desktop and ensure it is running.

# 2. Download the Project

Clone the GitHub repository or download it as a ZIP file and extract it.

Open the project folder in VS Code.

# 3. Environment Configuration

Copy the .env.example file and rename the copy to .env.

Configure the required database passwords and application secret key.

# Ensure the trained model is available at:

artifacts/phishtriage_model.joblib

# 4. Start the Application

Open the terminal in the project folder and run:

docker compose up --build -d

Open the application in your browser:

http://localhost:5000

# 5. Run Automated Tests (Optional)

docker compose exec web python -m unittest tests.test_prototype -v

# 6. Stop the Application

docker compose down

## Current Functionality

URL phishing detection

Machine learning classification using Random Forest

SHAP prediction explanations

Cybersecurity safety guidance

User registration, login and logout

Persistent personal scan history

Guest URL analysis

## Model Performance

Dataset: 100,871 URL records

Accuracy: 99.71%

Phishing F1-score: 99.77%

## Future Development

Email and SMS phishing detection, interactive recovery assistance and account management.

## Disclaimer

This application is an academic prototype. Machine learning predictions do not guarantee website safety.