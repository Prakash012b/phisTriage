import joblib
import pandas as pd

from url_features import extract_url_features
from explain_prediction import create_explainer, explain_prediction


# Load the trained model.
model = joblib.load(
    "artifacts/phishtriage_model.joblib"
)

# Create the SHAP explainer.
explainer = create_explainer(model)

# Extract features from a sample URL.
url = "https://www.google.com"
features = extract_url_features(url)

# Convert features into model input.
input_data = pd.DataFrame(
    [features],
    columns=model.feature_names_in_
)

# Generate the prediction.
prediction = model.predict(input_data)[0]

print("URL:", url)
print("Model classes:", model.classes_)
print("Prediction:", prediction)

# Generate individual explanations.
explanations = explain_prediction(
    explainer,
    model,
    input_data
)

print("\nPrediction explanations:")

for explanation in explanations:
    print(explanation["message"])
    print("SHAP value:", explanation["contribution"])
    print()