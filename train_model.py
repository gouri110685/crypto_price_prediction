import pandas as pd
from sklearn.linear_model import LinearRegression
import pickle
import os

os.makedirs("models", exist_ok=True)

# -------- BITCOIN --------
btc = pd.read_csv("Bitcoin.csv")

btc["Target"] = btc["Close"].shift(-1)
btc = btc.dropna()

X_btc = btc[["Close"]]
y_btc = btc["Target"]

btc_model = LinearRegression()
btc_model.fit(X_btc, y_btc)

pickle.dump(btc_model, open("models/linear_bitcoin.pkl", "wb"))

# -------- ETHEREUM --------
eth = pd.read_csv("Ethereum.csv")

eth["Target"] = eth["Close"].shift(-1)
eth = eth.dropna()

X_eth = eth[["Close"]]
y_eth = eth["Target"]

eth_model = LinearRegression()
eth_model.fit(X_eth, y_eth)

pickle.dump(eth_model, open("models/linear_ethereum.pkl", "wb"))

print("Linear models created successfully!")