import base64
import hashlib
import json
import os
import time
from ecdsa import SECP256k1, VerifyingKey
from flask import Flask, jsonify, request
from flask_cors import CORS
app = Flask(__name__)
CORS(app)

# --- CRYPTOGRAPHIC UTILITIES ---
def verify_signature(
    public_key_pem: str, sender: str, recipient: str, amount: float, signature_b64: str
) -> bool:
    """Verifies that the transaction was signed by the owner of the private key."""
    if sender is None or sender == "0":
        return True  # Mining rewards don't require signatures

    if not signature_b64 or not public_key_pem:
        return False

    try:
        # Reconstruct the exact payload that was signed
        tx_data = json.dumps(
            {"sender": sender, "recipient": recipient, "amount": amount}, sort_keys=True
        )
        signature_bytes = base64.b64decode(signature_b64)
        vk = VerifyingKey.from_pem(public_key_pem.encode("utf-8"))

        # Verify cryptographic proof
        return vk.verify(signature_bytes, tx_data.encode("utf-8"))
    except Exception:
        return False


# --- BLOCKCHAIN CORE CLASSES ---
class Transaction:

    def __init__(self, sender, recipient, amount, signature=None, public_key_pem=None):
        self.sender = sender
        self.recipient = recipient
        self.amount = amount
        self.signature = signature
        self.public_key_pem = public_key_pem

    def to_dict(self):
        return {
            "sender": self.sender,
            "recipient": self.recipient,
            "amount": self.amount,
            "signature": self.signature,
            "public_key_pem": self.public_key_pem,
        }


class Block:

    def __init__(
        self, index, transactions, previous_hash="", nonce=0, timestamp=None, hash=None
    ):
        self.index = index
        self.timestamp = timestamp if timestamp else time.time()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = hash if hash else self.calculate_hash()

    def calculate_hash(self):
        tx_data = [
            tx.to_dict() if isinstance(tx, Transaction) else tx for tx in self.transactions
        ]
        block_string = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "transactions": tx_data,
                "previous_hash": self.previous_hash,
                "nonce": self.nonce,
            },
            sort_keys=True,
        ).encode()
        return hashlib.sha256(block_string).hexdigest()

    def mine_block(self, difficulty):
        target = "0" * difficulty
        while self.hash[:difficulty] != target:
            self.nonce += 1
            self.hash = self.calculate_hash()

    def to_dict(self):
        tx_data = [
            tx.to_dict() if isinstance(tx, Transaction) else tx for tx in self.transactions
        ]
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": tx_data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash,
        }


class Blockchain:

    def __init__(self, filename="bhb_blockchain.json"):
        self.filename = filename
        self.difficulty = 4
        self.pending_transactions = []
        self.max_supply = 21_000_000
        self.mining_reward = 50

        if os.path.exists(self.filename):
            self.load_chain()
        else:
            self.chain = [self.create_genesis_block()]
            self.save_chain()

    def create_genesis_block(self):
        return Block(0, ["Genesis Block - Bouhoubeini (BHB) Core Secured"], "0")

    def get_latest_block(self):
        return self.chain[-1]

    def add_transaction(self, sender, recipient, amount, signature, public_key_pem):
        # Strict Cryptographic Verification Gate
        if not verify_signature(public_key_pem, sender, recipient, amount, signature):
            raise ValueError(
                "❌ Cryptographic Error: Invalid signature or unauthorized transaction!"
            )

        tx = Transaction(sender, recipient, amount, signature, public_key_pem)
        self.pending_transactions.append(tx)
        return len(self.chain) + 1

    def mine_pending_transactions(self, miner_address):
        reward_tx = Transaction(None, miner_address, self.mining_reward)
        self.pending_transactions.append(reward_tx)

        new_block = Block(
            index=len(self.chain),
            transactions=self.pending_transactions,
            previous_hash=self.get_latest_block().hash,
        )
        new_block.mine_block(self.difficulty)

        self.chain.append(new_block)
        self.pending_transactions = []
        self.save_chain()
        return new_block

    def get_balance_of_address(self, address):
        balance = 0
        for block in self.chain:
            for tx in block.transactions:
                if isinstance(tx, Transaction):
                    if tx.sender == address:
                        balance -= tx.amount
                    if tx.recipient == address:
                        balance += tx.amount
        return balance

    def save_chain(self):
        chain_data = [block.to_dict() for block in self.chain]
        with open(self.filename, "w") as f:
            json.dump(chain_data, f, indent=4)

    def load_chain(self):
        with open(self.filename, "r") as f:
            chain_data = json.load(f)
            self.chain = []
            for block_dict in chain_data:
                txs = []
                for tx in block_dict["transactions"]:
                    if isinstance(tx, dict) and "sender" in tx:
                        txs.append(
                            Transaction(
                                tx["sender"],
                                tx["recipient"],
                                tx["amount"],
                                tx.get("signature"),
                                tx.get("public_key_pem"),
                            )
                        )
                    else:
                        txs.append(tx)

                block = Block(
                    index=block_dict["index"],
                    transactions=txs,
                    previous_hash=block_dict["previous_hash"],
                    nonce=block_dict["nonce"],
                    timestamp=block_dict["timestamp"],
                    hash=block_dict["hash"],
                )
                self.chain.append(block)


blockchain = Blockchain()


# --- FLASK API ENDPOINTS ---
@app.route("/chain", methods=["GET"])
def get_chain():
    return (
        jsonify(
            {"chain": [block.to_dict() for block in blockchain.chain], "length": len(blockchain.chain)}
        ),
        200,
    )


@app.route("/transactions/new", methods=["POST"])
def new_transaction():
    values = request.get_json()
    required = ["sender", "recipient", "amount", "signature", "public_key_pem"]

    if not all(k in values for k in required):
        return jsonify({"message": "Missing required fields or signature data"}), 400

    try:
        block_index = blockchain.add_transaction(
            sender=values["sender"],
            recipient=values["recipient"],
            amount=values["amount"],
            signature=values["signature"],
            public_key_pem=values["public_key_pem"],
        )
        return (
            jsonify({"message": f"Transaction authenticated and pooled for Block {block_index}"}),
            201,
        )
    except ValueError as e:
        return jsonify({"message": str(e)}), 401


@app.route("/mine", methods=["POST"])
def mine():
    values = request.get_json()
    if not values or "miner_address" not in values:
        return jsonify({"message": "miner_address is required"}), 400

    block = blockchain.mine_pending_transactions(values["miner_address"])
    return (
        jsonify({"message": "New Block Mined Successfully!", "block": block.to_dict()}),
        200,
    )


@app.route("/balance/<address>", methods=["GET"])
def get_balance(address):
    balance = blockchain.get_balance_of_address(address)
    return jsonify({"address": address, "balance": balance}), 200

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
