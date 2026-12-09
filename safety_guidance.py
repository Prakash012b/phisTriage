# Provide basic safety advice based on the ML prediction.

def get_safety_guidance(prediction):

    # Guidance for URLs classified as phishing.
    if prediction == "Phishing":
        return [
            "Avoid opening the submitted link.",
            "Do not enter passwords or personal information.",
            "Verify the sender using a trusted contact method.",
            "Report suspicious messages to the relevant organisation."
        ]

    # Guidance for URLs classified as legitimate.
    elif prediction == "Legitimate":
        return [
            "Check that the website address is correct.",
            "Verify the sender before trusting unexpected links.",
            "Be cautious when entering sensitive information.",
            "A legitimate prediction does not guarantee website safety."
        ]

    # Fallback guidance for unexpected prediction values.
    return [
        "The URL could not be confidently assessed.",
        "Verify the website independently before proceeding."
    ]