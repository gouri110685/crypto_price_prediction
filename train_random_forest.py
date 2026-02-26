import pandas as pd
from sklearn.ensemble import RandomForestRegressor
import pickle
import os

os.makedirs("models", exist_ok=True)

# -------- BITCOIN --------
btc = pd.read_csv("Bitcoin.csv")

btc["Target"] = btc["Close"].shift(-1)
btc = btc.dropna()

X_btc = btc[["Close"]]
y_btc = btc["Target"]

rf_btc = RandomForestRegressor(n_estimators=50)
rf_btc.fit(X_btc, y_btc)

pickle.dump(rf_btc, open("models/rf_bitcoin.pkl", "wb"))

# -------- ETHEREUM --------
eth = pd.read_csv("Ethereum.csv")

eth["Target"] = eth["Close"].shift(-1)
eth = eth.dropna()

X_eth = eth[["Close"]]
y_eth = eth["Target"]

rf_eth = RandomForestRegressor(n_estimators=50)
rf_eth.fit(X_eth, y_eth)

pickle.dump(rf_eth, open("models/rf_ethereum.pkl", "wb"))

print("Random Forest models created successfully!")