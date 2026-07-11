# 🪙 BHB Core (Bouhoubeini Blockchain)

**BHB Core** is a decentralized, open-source Proof-of-Work (PoW) blockchain protocol designed with a capped supply of 21 million coins and built-in cryptographic security using **ECDSA (SECP256k1)**.

---

## 🌟 Key Features

* **Capped Supply:** Max limit of `21,000,000 BHB`.
* **Consensus Engine:** Proof-of-Work (PoW) with dynamic SHA-256 mining block verification.
* **Cryptographic Authorization:** Every user transaction requires a digital signature (SECP256k1) verified by the node network before block entry.
* **RESTful Node API:** Native HTTP endpoints built using Flask for wallet integrations, miners, and transaction pooling.

---

## 🛠️ Project Structure

```text
├── node.py           # Core Blockchain engine & Flask REST API
├── .gitignore        # Ignores sensitive keys & local state files
└── README.md         # Protocol documentation