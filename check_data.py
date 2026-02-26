import pandas as pd

df = pd.read_csv("bitcoil_clean.csv")

print(df.head())
print("\nColumns:", df.columns.tolist())
print("\nTotal rows:", len(df))