
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

# 1. Load dataset
file_path = "data/raw/ML-EdgeIIoT-dataset.csv"
df = pd.read_csv(file_path, low_memory=False)

# 2. Select numeric features only
X = df.drop(columns=["Attack_label", "Attack_type"])
X = X.select_dtypes(include=["number"]).copy()

# 3. Target variable
y = df["Attack_label"]

# 4. Split data before fitting preprocessing
# 4. Split data using groups to prevent duplicate leakage
groups = pd.util.hash_pandas_object(X, index=False)

splitter = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

train_idx, test_idx = next(splitter.split(X, y, groups))

X_train = X.iloc[train_idx].copy()
X_test = X.iloc[test_idx].copy()

y_train = y.iloc[train_idx].copy()
y_test = y.iloc[test_idx].copy()
# DATA LEAKAGE AUDIT
train_hashes = pd.util.hash_pandas_object(X_train, index=False)
test_hashes = pd.util.hash_pandas_object(X_test, index=False)

overlap = set(train_hashes) & set(test_hashes)

print("\n========== DATA LEAKAGE AUDIT ==========")
print("Identical feature rows across train/test:", len(overlap))

if overlap:
    print("WARNING: Identical rows exist in both training and testing data!")
else:
    print("No identical feature rows found across splits.")

# 5. Create preprocessing pipeline
preprocessor = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler())
])
# CHECK IDENTICAL FEATURES WITH DIFFERENT LABELS
all_hashes = pd.util.hash_pandas_object(X, index=False)

group_labels = pd.DataFrame({
    "hash": all_hashes.values,
    "label": y.values
}).groupby("hash")["label"].nunique()

conflicts = (group_labels > 1).sum()

print("Feature groups with conflicting labels:", conflicts)
# 6. Fit only on training data
X_train_processed = preprocessor.fit_transform(X_train)

# 7. Transform test data without fitting
X_test_processed = preprocessor.transform(X_test)

print("\n========== DATA PREPARATION ==========")

print("Original dataset:", df.shape)
print("Selected features:", X.shape[1])

print("Training samples:", X_train_processed.shape[0])
print("Testing samples:", X_test_processed.shape[0])

print("Training class distribution:")
print(y_train.value_counts())

print("\nTesting class distribution:")
print(y_test.value_counts())

print("\nPrepared data successfully!")
