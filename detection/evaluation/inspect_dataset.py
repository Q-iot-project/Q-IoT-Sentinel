import pandas as pd

# Dataset file path
file_path = "data/raw/ML-EdgeIIoT-dataset.csv"

print("Loading dataset...")

# Read the dataset
df = pd.read_csv(file_path, low_memory=False)

print("\n========== DATASET INFORMATION ==========")

# Dataset dimensions
print("\nDataset shape:", df.shape)

# Column names
print("\nColumn names:")
for column in df.columns:
    print(column)

# Data types
print("\nData types:")
print(df.dtypes)

# Missing values
print("\nMissing values:")
print(df.isnull().sum())

# First five records
print("\nFirst five rows:")
print(df.head())

print("\n========== INSPECTION COMPLETED ==========")
print("\n========== LABEL DISTRIBUTION ==========")

print("\nAttack_label distribution:")
print(df["Attack_label"].value_counts())

print("\nAttack_label percentages:")
print(df["Attack_label"].value_counts(normalize=True) * 100)

print("\nAttack_type distribution:")
print(df["Attack_type"].value_counts())

print("\nNumber of duplicate rows:")
print(df.duplicated().sum())
print("\n========== LABEL VERIFICATION ==========")

# Compare binary labels with attack types
print(pd.crosstab(
    df["Attack_label"],
    df["Attack_type"]
))

print("\n========== DUPLICATE ANALYSIS ==========")

# Inspect labels of duplicated records
duplicate_rows = df[df.duplicated(keep=False)]

print(duplicate_rows[
    ["Attack_label", "Attack_type"]
].value_counts()) 

print("\n========== FEATURE TYPE ANALYSIS ==========")

# Exclude target columns
X = df.drop(columns=["Attack_label", "Attack_type"])

# Identify numeric and non-numeric columns
numeric_columns = X.select_dtypes(
    include=["number"]
).columns.tolist()

non_numeric_columns = X.select_dtypes(
    exclude=["number"]
).columns.tolist()

print("\nNumeric columns:", len(numeric_columns))
print(numeric_columns)

print("\nNon-numeric columns:", len(non_numeric_columns))
print(non_numeric_columns)

print("\n========== HIGH CARDINALITY ANALYSIS ==========")

for column in non_numeric_columns:
    print(
        column,
        "unique values:",
        X[column].nunique()
    )
