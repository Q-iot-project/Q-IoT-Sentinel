from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.model_selection import StratifiedGroupKFold
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.pipeline import Pipeline

SEED = 42
TRAIN_SIZE = 200
TEST_SIZE = 100
N_FEATURES = 4

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/raw/ML-EdgeIIoT-dataset.csv"

# 1. Load dataset
df = pd.read_csv(DATA_PATH, low_memory=False)

X = df.drop(columns=["Attack_label", "Attack_type"])
X = X.select_dtypes(include=["number"]).copy()
y = df["Attack_label"]

assert X.shape[1] == 42

# 2. Prevent data leakage
groups = pd.util.hash_pandas_object(X, index=False)

splitter = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=SEED
)

train_idx, test_idx = next(
    splitter.split(X, y, groups)
)

# 3. Select small stratified subsets
train_small, _ = train_test_split(
    train_idx,
    train_size=TRAIN_SIZE,
    stratify=y.iloc[train_idx],
    random_state=SEED
)

test_small, _ = train_test_split(
    test_idx,
    train_size=TEST_SIZE,
    stratify=y.iloc[test_idx],
    random_state=SEED
)

X_train = X.iloc[train_small].copy()
X_test = X.iloc[test_small].copy()

y_train = y.iloc[train_small].to_numpy()
y_test = y.iloc[test_small].to_numpy()

# 4. Verify leakage prevention
overlap = set(groups.iloc[train_small]).intersection(
    set(groups.iloc[test_small])
)

assert len(overlap) == 0, "Data leakage detected!"

# 5. Preprocessing and dimensionality reduction
preprocessor = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("standard_scaler", StandardScaler()),
    ("pca", PCA(
        n_components=N_FEATURES,
        random_state=SEED
    )),
    ("angle_scaler", MinMaxScaler(
        feature_range=(0, np.pi),
        clip=True
    ))
])

# Fit only on training data
X_train_q = preprocessor.fit_transform(X_train)
X_test_q = preprocessor.transform(X_test)

assert np.isfinite(X_train_q).all()
assert np.isfinite(X_test_q).all()

# 6. Display experiment information
print("\nQUANTUM DATA PREPARATION")
print("-" * 45)

print("Original dataset:", df.shape)
print("Original features:", X.shape[1])
print("Reduced features:", N_FEATURES)
print("Number of qubits:", N_FEATURES)

print("Training shape:", X_train_q.shape)
print("Testing shape:", X_test_q.shape)

print("Training distribution:")
print(pd.Series(y_train).value_counts().sort_index())

print("Testing distribution:")
print(pd.Series(y_test).value_counts().sort_index())

print("Feature group overlap:", len(overlap))

print("PCA explained variance:")
print(
    preprocessor.named_steps["pca"]
    .explained_variance_ratio_
)

print("Total explained variance:",
      preprocessor.named_steps["pca"]
      .explained_variance_ratio_.sum())

print("Training range:",
      X_train_q.min(), X_train_q.max())

print("Testing range:",
      X_test_q.min(), X_test_q.max())

print("\nQuantum data preparation completed.")