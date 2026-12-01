
#PhishTriage - URL Dataset Preparation

#This script prepares the LegitPhish dataset for machine-learning
#training by using the same feature extractor as the Flask app.


#Preparation process
#LegitPhis CSV (with URLs and class labels)  --> 
#Data cleaning(Removed missing labels, invalid records and Duplicates)  -->
#Feature extraction (Used the same function as the Flask application)
#PRepared dataset ( Cleaned URL features ready for model training)


#This Script will:
"""
Read the original CSV.

Check missing or invalid values.

Remove duplicate URLs.

Extract features using your existing function.

Save the prepared dataset.

Create an audit file showing what happened.
"""



from pathlib import Path
import csv
import json

from url_features import extract_url_features


# 1. Define project file locations

# Find the folder containing this Python script.
PROJECT_ROOT = Path(__file__).resolve().parent

# Original downloaded dataset.
RAW_FILE = PROJECT_ROOT / "data" / "raw" / "url_features_extracted1.csv"

# Folder for prepared data.
PROCESSED_FOLDER = PROJECT_ROOT / "data" / "processed"

# Output files.
PREPARED_FILE = PROCESSED_FOLDER / "url_dataset_prepared.csv"
REJECTED_FILE = PROCESSED_FOLDER / "url_dataset_rejected.csv"
AUDIT_FILE = PROCESSED_FOLDER / "dataset_audit.json"


# 2. Check that the original dataset exists

if not RAW_FILE.exists():
    raise FileNotFoundError(
        f"Dataset not found: {RAW_FILE}"
    )

# Create the processed folder if it does not exist.
PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)


# 3. Read the original CSV file

valid_records = []
rejected_records = []

original_rows = 0
missing_url_count = 0
missing_label_count = 0
invalid_label_count = 0

with RAW_FILE.open("r", encoding="utf-8-sig", newline="") as file:

    reader = csv.DictReader(file)

    # Check that the required columns are present.
    required_columns = {"URL", "ClassLabel"}

    if not required_columns.issubset(reader.fieldnames or []):
        raise ValueError(
            "The CSV must contain URL and ClassLabel columns."
        )

    for row_number, row in enumerate(reader, start=2):

        original_rows += 1

        # Read and clean the URL text.
        url = (row.get("URL") or "").strip()

        # Read the class label.
        label_text = (row.get("ClassLabel") or "").strip()

        # Reject rows without a URL.
        if not url:
            missing_url_count += 1

            rejected_records.append({
                "row_number": row_number,
                "URL": url,
                "ClassLabel": label_text,
                "reason": "Missing URL"
            })

            continue

        # Reject rows without a class label.
        if not label_text:
            missing_label_count += 1

            rejected_records.append({
                "row_number": row_number,
                "URL": url,
                "ClassLabel": label_text,
                "reason": "Missing class label"
            })

            continue

        # Check that the label is a valid integer.
        try:
            label = int(label_text)

        except ValueError:
            invalid_label_count += 1

            rejected_records.append({
                "row_number": row_number,
                "URL": url,
                "ClassLabel": label_text,
                "reason": "Invalid class label"
            })

            continue

        # This dataset uses 0 for phishing and 1 for legitimate.
        if label not in (0, 1):
            invalid_label_count += 1

            rejected_records.append({
                "row_number": row_number,
                "URL": url,
                "ClassLabel": label_text,
                "reason": "Class label must be 0 or 1"
            })

            continue

        # Keep valid records for the next stage.
        valid_records.append({
            "row_number": row_number,
            "URL": url,
            "ClassLabel": label
        })


# 4. Remove duplicate URLs

# Group records by their exact URL text.
url_groups = {}

for record in valid_records:

    url = record["URL"]

    if url not in url_groups:
        url_groups[url] = []

    url_groups[url].append(record)


unique_records = []
duplicate_rows_removed = 0
conflicting_url_groups = 0

for url, records in url_groups.items():

    # Check whether duplicate URLs have different labels.
    labels = {
        record["ClassLabel"]
        for record in records
    }

    # Do not keep a URL if its duplicate records disagree.
    if len(labels) > 1:

        conflicting_url_groups += 1

        for record in records:
            rejected_records.append({
                "row_number": record["row_number"],
                "URL": record["URL"],
                "ClassLabel": record["ClassLabel"],
                "reason": "Duplicate URL has conflicting labels"
            })

        continue

    # Keep the first record for an identical URL.
    unique_records.append(records[0])

    # Record the number of duplicate rows removed.
    duplicate_rows_removed += len(records) - 1

    # Record the duplicate rows in the rejected file.
    for duplicate in records[1:]:

        rejected_records.append({
            "row_number": duplicate["row_number"],
            "URL": duplicate["URL"],
            "ClassLabel": duplicate["ClassLabel"],
            "reason": "Duplicate URL"
        })


# 5. Extract the application's URL features

prepared_records = []
feature_rejected_count = 0

for record in unique_records:

    url = record["URL"]
    label = record["ClassLabel"]

    try:
        # Reuse the feature extractor from the Flask app.
        features = extract_url_features(url)

        # Add the original URL and its target label.
        prepared_record = {
            "URL": url,
            "ClassLabel": label,
            "ClassName": (
                "Phishing" if label == 0 else "Legitimate"
            )
        }

        # Add all extracted feature values.
        prepared_record.update(features)

        prepared_records.append(prepared_record)

    except ValueError as error:

        feature_rejected_count += 1

        rejected_records.append({
            "row_number": record["row_number"],
            "URL": url,
            "ClassLabel": label,
            "reason": str(error)
        })


# 6. Save the prepared dataset

if prepared_records:

    # Use the first prepared record to determine column names.
    fieldnames = list(prepared_records[0].keys())

    with PREPARED_FILE.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(prepared_records)


# 7. Save rejected records

rejected_columns = [
    "row_number",
    "URL",
    "ClassLabel",
    "reason"
]

with REJECTED_FILE.open(
    "w",
    encoding="utf-8",
    newline=""
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=rejected_columns
    )

    writer.writeheader()
    writer.writerows(rejected_records)


# 8. Calculate the final class distribution

phishing_count = sum(
    1 for record in prepared_records
    if record["ClassLabel"] == 0
)

legitimate_count = sum(
    1 for record in prepared_records
    if record["ClassLabel"] == 1
)


# 9. Create a dataset audit summary

audit = {
    "original_rows": original_rows,
    "missing_url_rows": missing_url_count,
    "missing_label_rows": missing_label_count,
    "invalid_label_rows": invalid_label_count,
    "duplicate_rows_removed": duplicate_rows_removed,
    "conflicting_url_groups": conflicting_url_groups,
    "unique_records_before_feature_extraction": len(unique_records),
    "feature_rejected_rows": feature_rejected_count,
    "prepared_rows": len(prepared_records),
    "phishing_rows": phishing_count,
    "legitimate_rows": legitimate_count,
    "rejected_rows_total": len(rejected_records)
}

with AUDIT_FILE.open(
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        audit,
        file,
        indent=4
    )


# 10. Display the results

print("\nPhishTriage Dataset Preparation Complete")
print("----------------------------------------")

print(f"Original rows: {original_rows}")
print(f"Prepared rows: {len(prepared_records)}")
print(f"Phishing rows: {phishing_count}")
print(f"Legitimate rows: {legitimate_count}")
print(f"Duplicate rows removed: {duplicate_rows_removed}")
print(f"Rejected rows: {len(rejected_records)}")

print("\nOutput files:")
print(PREPARED_FILE)
print(REJECTED_FILE)
print(AUDIT_FILE)