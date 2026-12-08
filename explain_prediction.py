import shap
import numpy as np


# Readable names for the 12 URL features.
FEATURE_NAMES = {
    "url_length": "URL length",
    "hostname_length": "Hostname length",
    "path_length": "URL path length",
    "query_length": "Query length",
    "dot_count": "Number of dots",
    "hyphen_count": "Number of hyphens",
    "digit_count": "Number of digits",
    "has_ip_address": "IP address in hostname",
    "uses_https": "HTTPS usage",
    "has_at_symbol": "Presence of @ symbol",
    "subdomain_count": "Number of subdomains",
    "has_punycode": "Punycode usage"
}


# Create a SHAP explainer for the trained Random Forest model.
def create_explainer(model):
    return shap.TreeExplainer(model)


# Explain an individual URL prediction.
def explain_prediction(explainer, model, input_data):

    # Calculate SHAP values for the submitted URL.
    shap_values = explainer.shap_values(input_data)

    # Find the position of the phishing class.
    # Our dataset uses 0 for phishing and 1 for legitimate.
    phishing_index = list(model.classes_).index(0)

    # Handle different SHAP output formats.
    if isinstance(shap_values, list):
        contributions = shap_values[phishing_index][0]
    else:
        contributions = shap_values[0, :, phishing_index]

    # Sort features by the strength of their contribution.
    ranked_features = np.argsort(
        np.abs(contributions)
    )[::-1]

    explanations = []

    # Select the three most influential features.
    for index in ranked_features:

        feature_name = input_data.columns[index]
        feature_value = input_data.iloc[0, index]
        contribution = float(contributions[index])

        # Ignore features with negligible contributions.
        if abs(contribution) < 0.000001:
            continue

        # Determine which classification the feature supports.
        if contribution > 0:
            direction = "Phishing"
        else:
            direction = "Legitimate"

        readable_name = FEATURE_NAMES.get(
            feature_name, feature_name
        )

        # Create a readable explanation.
        explanation = (
            f"{readable_name} ({feature_value}) "
            f"contributed towards a "
            f"{direction.lower()} classification."
        )

        explanations.append({
            "feature": readable_name,
            "value": feature_value,
            "direction": direction,
            "contribution": round(contribution, 6),
            "message": explanation
        })

        # Return a maximum of three explanations.
        if len(explanations) == 3:
            break

    return explanations