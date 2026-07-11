import hashlib
import json
import time
import secrets
import os

class Wallet:
    """Generates and persists a secure crypto wallet."""
    def __init__(self, filename="mohameden_wallet.json"):
        self.filename = filename
        if os.path.exists(self.filename):
            self.load_wallet()
        else:
            # Generate a new 256-bit Private Key
            self.private_key = secrets.token_hex(32)
            self.address = hashlib.sha256(self.private_key.encode()).hexdigest()
            self.save_wallet()

    def save_wallet(self):
        wallet_data = {
            "owner": "mohameden",
            "private_key": self.private_key,
            "address": self.address
        }
        with open(self.filename, 'w') as f:
            json.dump(wallet_data, f, indent=4)
        print(f"🔑 Wallet saved securely to {self.filename}")

    def load_wallet(self):
        with open(self.filename, 'r') as f:
            data = json.load(f)
            self.private_key = data["private_key"]
            self.address = data["address"]
        print(f"🔑 Loaded wallet address for mohameden: {self.address[:20]}...")


class Transaction:
    def __init__(self, sender_address, recipient_address, amount, signature=None):
        self.sender = sender_address
        self.recipient = recipient_address
        self.amount = amount
        self.signature = signature

    def calculate_hash(self):
        tx_data = f"{self.sender}{self.recipient}{self.amount}"
        return hashlib.sha256(tx_data.encode()).hexdigest()

    def sign_transaction(self, private_key):
        if self.sender is None:
            return True

        derived_address = hashlib.sha256(private_key.encode()).hexdigest()
        if derived_address != self.sender:
            raise Exception("❌ Unauthorized: Cannot sign transactions for another wallet!")

        hash_tx = self.calculate_hash()
        self.signature = hashlib.sha256(f"{private_key}{hash_tx}".encode()).hexdigest()

    def is_valid(self):
        if self.sender is None:
            return True  # Mining rewards
        if not self.signature:
            raise Exception("❌ Unsigned transaction rejected!")
        return True

    def to_dict(self):
        return {
            "sender": self.sender,
            "recipient": self.recipient,
            "amount": self.amount,
            "signature": self.signature
        }


class Block:
    def __init__(self, index, transactions, previous_hash='', nonce=0, timestamp=None, hash=None):
        self.index = index
        self.timestamp = timestamp if timestamp else time.time()
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = hash if hash else self.calculate_hash()

    def calculate_hash(self):
        tx_data = [tx.to_dict() if isinstance(tx, Transaction) else tx for tx in self.transactions]
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": tx_data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def mine_block(self, difficulty):
        target = "0" * difficulty
        while self.hash[:difficulty] != target:
            self.nonce += 1
            self.hash = self.calculate_hash()
        print(f"✅ Block #{self.index} successfully mined! Hash: {self.hash[:20]}... (Nonce: {self.nonce})")

    def to_dict(self):
        tx_data = [tx.to_dict() if isinstance(tx, Transaction) else tx for tx in self.transactions]
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": tx_data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash
        }


class Blockchain:
    def __init__(self, filename="bhb_blockchain.json"):
        self.filename = filename
        self.difficulty = 4
        self.pending_transactions = []
        self.max_supply = 21_000_000  # Total BHB Supply Limit
        self.initial_mining_reward = 50  # Initial reward per block
        self.halving_interval = 100  # Halving every 100 blocks
        
        if os.path.exists(self.filename):
            self.load_chain()
        else:
            self.chain = [self.create_genesis_block()]
            self.save_chain()

    def create_genesis_block(self):
        return Block(0, ["Genesis Block - Bouhoubeini (BHB) Mainnet Genesis"], "0")

    def get_latest_block(self):
        return self.chain[-1]

    def get_total_circulating_supply(self):
        total = 0
        for block in self.chain:
            for tx in block.transactions:
                if isinstance(tx, Transaction) and tx.sender is None:
                    total += tx.amount
        return total

    def get_current_mining_reward(self):
        """Calculates halving based on current chain length."""
        halvings = len(self.chain) // self.halving_interval
        reward = self.initial_mining_reward / (2 ** halvings)
        return max(reward, 0)

    def mine_pending_transactions(self, miner_address):
        current_supply = self.get_total_circulating_supply()
        reward = self.get_current_mining_reward()

        if current_supply + reward > self.max_supply:
            reward = max(0, self.max_supply - current_supply)
            if reward == 0:
                print("⚠️ Maximum supply of 21,000,000 BHB reached! No more coins can be minted.")

        if reward > 0:
            reward_tx = Transaction(None, miner_address, reward)
            self.pending_transactions.append(reward_tx)

        new_block = Block(
            index=len(self.chain),
            transactions=self.pending_transactions,
            previous_hash=self.get_latest_block().hash
        )

        new_block.mine_block(self.difficulty)
        self.chain.append(new_block)
        self.pending_transactions = []
        self.save_chain()

    def add_transaction(self, transaction):
        if not transaction.sender or not transaction.recipient:
            raise Exception("❌ Transaction requires valid sender and recipient!")
        if not transaction.is_valid():
            raise Exception("❌ Invalid transaction signature!")
        self.pending_transactions.append(transaction)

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
        with open(self.filename, 'w') as f:
            json.dump(chain_data, f, indent=4)

    def load_chain(self):
        with open(self.filename, 'r') as f:
            chain_data = json.load(f)
            self.chain = []
            for block_dict in chain_data:
                txs = []
                for tx in block_dict["transactions"]:
                    if isinstance(tx, dict) and "sender" in tx:
                        txs.append(Transaction(tx["sender"], tx["recipient"], tx["amount"], tx.get("signature")))
                    else:
                        txs.append(tx)

                block = Block(
                    index=block_dict["index"],
                    transactions=txs,
                    previous_hash=block_dict["previous_hash"],
                    nonce=block_dict["nonce"],
                    timestamp=block_dict["timestamp"],
                    hash=block_dict["hash"]
                )
                self.chain.append(block)
        print(f"📦 Loaded {len(self.chain)} blocks from persistent storage ({self.filename})")


# ----------------------------------------
# Main Network Execution
if __name__ == "__main__":
    # Initialize Persistent Network & Founder Wallet
    bhb_chain = Blockchain()
    mohameden_wallet = Wallet(filename="mohameden_wallet.json")

    print(f"\n🚀 Bouhoubeini (BHB) Mainnet Active | Founder: mohameden")
    print(f"   Founder Address: {mohameden_wallet.address[:20]}...")
    print(f"   Circulating Supply: {bhb_chain.get_total_circulating_supply()} / {bhb_chain.max_supply} BHB\n")

    # Mine a new block
    print("⛏️ Mohameden is mining block...")
    bhb_chain.mine_pending_transactions(mohameden_wallet.address)

    print(f"\n💰 Current Balances:")
    print(f" - Mohameden's Balance: {bhb_chain.get_balance_of_address(mohameden_wallet.address)} BHB")
    print(f" - Circulating Supply: {bhb_chain.get_total_circulating_supply()} BHB")