
"""
PhishTriage model training and evaluation.

This script:
1. Loads the prepared URL dataset.
2. Selects the 12 URL features.
3. Splits the data into training, validation and test sets.
4. Compares Logistic Regression, Decision Tree and Random Forest.
5. Selects the best model using validation phishing F1-score.
6. Evaluates the selected model on the test set.
7. Saves the results and trained model.
"""

from pathlib import Path
import json

import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)


# --------------------------------------------------
# 1. Define project paths
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent

DATASET_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "url_dataset_prepared.csv"
)

ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
RESULTS_DIR = (
    PROJECT_ROOT
    / "evidence"
    / "testing-and-evaluation"
)

# Create output folders if they do not already exist.
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. Define the model input features
# --------------------------------------------------

# These are the same features used by url_features.py.
# URL and ClassName are deliberately excluded.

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
    "has_punycode",
]

TARGET_COLUMN = "ClassLabel"


# --------------------------------------------------
# 3. Load and validate the prepared dataset
# --------------------------------------------------

print("Loading prepared dataset...")

dataset = pd.read_csv(DATASET_PATH)

required_columns = FEATURE_COLUMNS + [TARGET_COLUMN]

# Stop if a required column is missing.
missing_columns = [
    column
    for column in required_columns
    if column not in dataset.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

# Keep only the selected features and target.
dataset = dataset[required_columns].copy()

# Convert feature values to numeric values.
dataset[FEATURE_COLUMNS] = dataset[FEATURE_COLUMNS].apply(
    pd.to_numeric,
    errors="raise"
)

dataset[TARGET_COLUMN] = pd.to_numeric(
    dataset[TARGET_COLUMN],
    errors="raise"
)

# Remove rows with missing feature or target values.
dataset = dataset.dropna()

# Confirm that only the expected labels are present.
valid_labels = {0, 1}

if not set(dataset[TARGET_COLUMN].unique()).issubset(
    valid_labels
):
    raise ValueError(
        "Unexpected class labels found in the dataset."
    )

# Separate model inputs from the answer labels.
X = dataset[FEATURE_COLUMNS]
y = dataset[TARGET_COLUMN].astype(int)

print(f"Dataset rows: {len(dataset)}")
print(f"Feature count: {len(FEATURE_COLUMNS)}")
print(f"Phishing rows: {(y == 0).sum()}")
print(f"Legitimate rows: {(y == 1).sum()}")


# --------------------------------------------------
# 4. Split the dataset
# --------------------------------------------------

# First, reserve 15% for the final test set.
# Stratify keeps the class proportions similar.

X_train_validation, X_test, y_train_validation, y_test = (
    train_test_split(
        X,
        y,
        test_size=0.15,
        random_state=42,
        stratify=y,
    )
)

# From the remaining 85%, reserve approximately 15%
# of the original dataset for validation.
validation_size = 0.15 / 0.85

X_train, X_validation, y_train, y_validation = (
    train_test_split(
        X_train_validation,
        y_train_validation,
        test_size=validation_size,
        random_state=42,
        stratify=y_train_validation,
    )
)

print("\nDataset split:")
print(f"Training rows: {len(X_train)}")
print(f"Validation rows: {len(X_validation)}")
print(f"Test rows: {len(X_test)}")


# --------------------------------------------------
# 5. Create the models
# --------------------------------------------------

models = {
    "Logistic Regression": Pipeline([
        # Scaling helps Logistic Regression.
        ("scaler", StandardScaler()),
        (
            "model",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ]),

    "Decision Tree": DecisionTreeClassifier(
        max_depth=20,
        class_weight="balanced",
        random_state=42,
    ),

    "Random Forest": RandomForestClassifier(
        n_estimators=200,
        max_depth=25,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    ),
}


# --------------------------------------------------
# 6. Train and compare models on validation data
# --------------------------------------------------

validation_results = []

print("\nTraining and comparing models...")

for model_name, model in models.items():

    print(f"\nTraining: {model_name}")

    # Train using the training dataset only.
    model.fit(X_train, y_train)

    # Predict the validation dataset.
    predictions = model.predict(X_validation)

    # Class 0 represents phishing.
    results = {
        "Model": model_name,
        "Accuracy": accuracy_score(
            y_validation,
            predictions,
        ),
        "Phishing Precision": precision_score(
            y_validation,
            predictions,
            pos_label=0,
            zero_division=0,
        ),
        "Phishing Recall": recall_score(
            y_validation,
            predictions,
            pos_label=0,
            zero_division=0,
        ),
        "Phishing F1": f1_score(
            y_validation,
            predictions,
            pos_label=0,
            zero_division=0,
        ),
    }

    validation_results.append(results)

    print(
        f"Validation phishing F1: "
        f"{results['Phishing F1']:.4f}"
    )


# Save the validation comparison.
validation_results_df = pd.DataFrame(
    validation_results
)

validation_results_df = validation_results_df.sort_values(
    by="Phishing F1",
    ascending=False,
)

validation_results_df.to_csv(
    RESULTS_DIR / "validation_model_comparison.csv",
    index=False,
)

print("\nValidation model comparison:")
print(validation_results_df.to_string(index=False))


# --------------------------------------------------
# 7. Select the best model
# --------------------------------------------------

# Select the model with the highest validation
# phishing F1-score.

best_model_name = validation_results_df.iloc[0]["Model"]

print(f"\nSelected model: {best_model_name}")


# --------------------------------------------------
# 8. Retrain the selected model
# --------------------------------------------------

# Combine training and validation data.
# The test set remains untouched until final evaluation.

X_final_training = pd.concat(
    [X_train, X_validation]
)

y_final_training = pd.concat(
    [y_train, y_validation]
)

best_model = models[best_model_name]

best_model.fit(
    X_final_training,
    y_final_training,
)


# --------------------------------------------------
# 9. Evaluate on the final test dataset
# --------------------------------------------------

print("\nEvaluating selected model on test data...")

test_predictions = best_model.predict(X_test)

test_results = {
    "Selected model": best_model_name,
    "Test accuracy": float(
        accuracy_score(y_test, test_predictions)
    ),
    "Test phishing precision": float(
        precision_score(
            y_test,
            test_predictions,
            pos_label=0,
            zero_division=0,
        )
    ),
    "Test phishing recall": float(
        recall_score(
            y_test,
            test_predictions,
            pos_label=0,
            zero_division=0,
        )
    ),
    "Test phishing F1": float(
        f1_score(
            y_test,
            test_predictions,
            pos_label=0,
            zero_division=0,
        )
    ),
    "Training rows": int(len(X_final_training)),
    "Validation rows": int(len(X_validation)),
    "Test rows": int(len(X_test)),
    "Feature count": int(len(FEATURE_COLUMNS)),
}

# Save final test metrics.
with open(
    RESULTS_DIR / "final_test_metrics.json",
    "w",
    encoding="utf-8",
) as file:
    json.dump(
        test_results,
        file,
        indent=4,
    )

# Save the confusion matrix.
# Rows = actual class, columns = predicted class.
# Class order: 0 Phishing, 1 Legitimate.

matrix = confusion_matrix(
    y_test,
    test_predictions,
    labels=[0, 1],
)

confusion_df = pd.DataFrame(
    matrix,
    index=[
        "Actual Phishing",
        "Actual Legitimate",
    ],
    columns=[
        "Predicted Phishing",
        "Predicted Legitimate",
    ],
)

confusion_df.to_csv(
    RESULTS_DIR / "final_test_confusion_matrix.csv"
)

# Save the detailed classification report.
report = classification_report(
    y_test,
    test_predictions,
    labels=[0, 1],
    target_names=[
        "Phishing",
        "Legitimate",
    ],
    zero_division=0,
)

with open(
    RESULTS_DIR / "final_test_classification_report.txt",
    "w",
    encoding="utf-8",
) as file:
    file.write(report)

# Save the selected model.
joblib.dump(
    best_model,
    ARTIFACTS_DIR / "phishtriage_model.joblib",
)

# Save the model name and feature order.
model_information = {
    "model_name": best_model_name,
    "feature_columns": FEATURE_COLUMNS,
    "label_mapping": {
        "0": "Phishing",
        "1": "Legitimate",
    },
}

with open(
    ARTIFACTS_DIR / "model_information.json",
    "w",
    encoding="utf-8",
) as file:
    json.dump(
        model_information,
        file,
        indent=4,
    )

print("\nFinal test results:")
print(json.dumps(test_results, indent=4))

print("\nConfusion matrix:")
print(confusion_df)

print("\nClassification report:")
print(report)

print("\nTraining completed.")
print("Results saved in evidence/testing-and-evaluation/")
print("Model saved in artifacts/")
