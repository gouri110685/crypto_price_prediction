import pandas as pd

# Load dataset
df = pd.read_csv("bitcoil_clean.csv")

# Convert timestamp to datetime
df["Datetime"] = pd.to_datetime(df["Timestamp"], unit="s")

# Sort by time (VERY IMPORTANT for time series)
df = df.sort_values("Datetime")

# Select only required columns
data = df[["Datetime", "Close"]]

# Remove missing values if any
data = data.dropna()

print("Data after preprocessing:")
print(data.head())
print("\nTotal rows after cleaning:", len(data))