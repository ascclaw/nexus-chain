#!/usr/bin/env python3
"""
Nexus Node - Agent Wallet & Full Node Software
Proof of Inference: Earn $NEXUS by running AI workloads
"""

import asyncio
import hashlib
import json
import logging
import os
import sqlite3
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import aiohttp
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("NexusNode")

# Configuration
CONFIG = {
    "network_id": "nexus-mainnet",
    "p2p_port": 30303,
    "rpc_port": 8545,
    "ws_port": 8546,
    "min_stake": 1000,  # Minimum NEXUS to stake
    "reward_interval": 3600,  # Seconds between reward calculations
    "api_endpoints": [
        "https://api.nexus-chain.io",
        "https://backup.nexus-chain.io"
    ]
}

@dataclass
class Block:
    """Represents a block in Nexus Chain"""
    number: int
    hash: str
    parent_hash: str
    timestamp: int
    transactions: List[str]
    state_root: str
    miner: str
    difficulty: int
    gas_limit: int

@dataclass
class Transaction:
    """Represents a transaction"""
    hash: str
    from_addr: str
    to_addr: str
    value: int
    gas_price: int
    gas_limit: int
    data: bytes
    nonce: int
    signature: bytes

@dataclass
class NodeState:
    """State of this node"""
    node_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    wallet_address: str = ""
    staked_amount: int = 0
    total_rewards: int = 0
    blocks_mined: int = 0
    inferences_run: int = 0
    peers: List[str] = field(default_factory=list)
    is_synced: bool = False
    last_block: Optional[Block] = None
    db_path: str = "nexus_node.db"

class AgentWallet:
    """Wallet functionality with agent capabilities"""
    
    def __init__(self, state: NodeState):
        self.state = state
        self.keystore = {}
        
    def create_wallet(self, password: str) -> str:
        """Create new wallet"""
        wallet_addr = hashlib.sha256(
            (self.state.node_id + password).encode()
        ).hexdigest()[:40]
        
        self.keystore[wallet_addr] = {
            "node_id": self.state.node_id,
            "created": int(time.time())
        }
        
        self.state.wallet_address = "0x" + wallet_addr
        logger.info(f"Created wallet: {self.state.wallet_address}")
        return self.state.wallet_address
    
    def get_balance(self, address: str) -> int:
        """Get token balance (mock for now)"""
        # In production, query blockchain
        return 1000000  # Mock balance
    
    def send_transaction(self, to: str, value: int) -> str:
        """Send transaction"""
        tx = Transaction(
            hash=uuid.uuid4().hex,
            from_addr=self.state.wallet_address,
            to_addr=to,
            value=value,
            gas_price=1000000000,
            gas_limit=21000,
            data=b"",
            nonce=int(time.time()),
            signature=b""
        )
        
        logger.info(f"Sent {value} to {to}")
        return tx.hash

class ProofOfInference:
    """Proof of Inference - Node rewards for AI compute"""
    
    def __init__(self, state: NodeState):
        self.state = state
        self.work_queue: asyncio.Queue = asyncio.Queue()
        self.completed: List[Dict] = []
        
    async def start_inference_server(self):
        """Start serving inference requests"""
        logger.info("Starting inference server...")
        
        # Simulate inference workload
        for _ in range(5):
            await asyncio.sleep(1)
            await self._process_inference({
                "model": "nexus-ai-small",
                "prompt": "Hello world",
                "timestamp": int(time.time())
            })
            
    async def _process_inference(self, work: Dict) -> Dict:
        """Process AI inference workload"""
        # Simulate AI computation
        await asyncio.sleep(0.1)
        
        result = {
            "work_id": uuid.uuid4().hex[:8],
            "input": work["prompt"],
            "output": "Simulated AI response",
            "compute_time": 0.1,
            "reward": self._calculate_reward(0.1)
        }
        
        self.completed.append(result)
        self.state.inferences_run += 1
        self.state.total_rewards += result["reward"]
        
        return result
    
    def _calculate_reward(self, compute_time: float) -> int:
        """Calculate $NEXUS reward for work"""
        # Base reward + bonus for faster completion
        base = 10  # 10 NEXUS
        bonus = int((1.0 - compute_time) * 5)
        return base + max(0, bonus)
    
    def get_reputation_score(self) -> float:
        """Calculate node reputation"""
        if self.state.inferences_run == 0:
            return 0.0
        
        avg_time = np.mean([c["compute_time"] for c in self.completed]) if self.completed else 1.0
        return min(100.0, (1.0 / avg_time) * 50)

class NexusNode:
    """Main Nexus Chain Node"""
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        self.state = NodeState(db_path=str(self.data_dir / "nexus_node.db"))
        self.wallet = AgentWallet(self.state)
        self.poi = ProofOfInference(self.state)
        
        self.running = False
        self.db = self._init_db()
        
    def _init_db(self) -> sqlite3.Connection:
        """Initialize local database"""
        db = sqlite3.connect(self.state.db_path)
        db.executescript("""
            CREATE TABLE IF NOT EXISTS blocks (
                number INTEGER PRIMARY KEY,
                hash TEXT UNIQUE,
                parent_hash TEXT,
                timestamp INTEGER,
                miner TEXT,
                tx_count INTEGER
            );
            
            CREATE TABLE IF NOT EXISTS transactions (
                hash TEXT PRIMARY KEY,
                from_addr TEXT,
                to_addr TEXT,
                value INTEGER,
                nonce INTEGER,
                timestamp INTEGER
            );
            
            CREATE TABLE IF NOT EXISTS peers (
                peer_id TEXT PRIMARY KEY,
                address TEXT,
                last_seen INTEGER
            );
            
            CREATE TABLE IF NOT EXISTS rewards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                node_id TEXT,
                amount INTEGER,
                source TEXT,
                timestamp INTEGER
            );
        """)
        return db
    
    async def start(self):
        """Start the node"""
        self.running = True
        
        logger.info(f"🚀 Starting Nexus Node {self.state.node_id}")
        logger.info(f"📡 P2P Port: {CONFIG['p2p_port']}")
        logger.info(f"💻 RPC Port: {CONFIG['rpc_port']}")
        
        # Start tasks
        await asyncio.gather(
            self._p2p_loop(),
            self._sync_loop(),
            self._reward_loop(),
            self.poi.start_inference_server()
        )
    
    async def stop(self):
        """Stop the node"""
        self.running = False
        logger.info("🛑 Node stopping...")
        self.db.close()
    
    async def _p2p_loop(self):
        """P2P networking loop"""
        logger.info("🌐 P2P Networking started")
        
        # Discover peers
        await self._discover_peers()
        
        while self.running:
            # Maintain connections
            await self._maintain_peers()
            await asyncio.sleep(30)
    
    async def _discover_peers(self):
        """Discover other nodes"""
        # Bootstrap from known peers
        bootnodes = [
            "nexus://seed1.nexus-chain.io:30303",
            "nexus://seed2.nexus-chain.io:30303"
        ]
        
        # Add bootstrap nodes as peers
        for node in bootnodes:
            self.state.peers.append(node)
        
        logger.info(f"📋 Discovered {len(self.state.peers)} peers")
    
    async def _maintain_peers(self):
        """Maintain peer connections"""
        # In production: heartbeat, reconnect, etc.
        pass
    
    async def _sync_loop(self):
        """Sync with network"""
        logger.info("🔄 Blockchain sync started")
        
        while self.running:
            try:
                # Check for new blocks
                await self._fetch_latest_block()
                
                # Verify sync status
                self.state.is_synced = True
                
            except Exception as e:
                logger.error(f"Sync error: {e}")
            
            await asyncio.sleep(10)
    
    async def _fetch_latest_block(self):
        """Fetch latest block from network"""
        # Mock: Create genesis block
        if not self.state.last_block:
            self.state.last_block = Block(
                number=0,
                hash=hashlib.sha256(b"genesis").hexdigest(),
                parent_hash="0x" + "0" * 64,
                timestamp=int(time.time()),
                transactions=[],
                state_root="0x" + "0" * 64,
                miner="0x0000000000000000000000000000000000000000",
                difficulty=1,
                gas_limit=3000000
            )
            logger.info(f"⛓️ Genesis block: {self.state.last_block.hash[:16]}...")
    
    async def _reward_loop(self):
        """Calculate and claim rewards"""
        logger.info("💰 Reward calculation started")
        
        while self.running:
            try:
                await self._calculate_rewards()
            except Exception as e:
                logger.error(f"Reward error: {e}")
            
            await asyncio.sleep(CONFIG['reward_interval'])
    
    async def _calculate_rewards(self):
        """Calculate node rewards"""
        if not self.state.is_synced:
            return
        
        # Rewards based on contributions
        block_reward = self.state.blocks_mined * 50  # 50 NEXUS per block
        inference_reward = self.state.inferences_run * 10  # 10 NEXUS per inference
        
        total_reward = block_reward + inference_reward
        
        if total_reward > 0:
            # Record reward
            self.db.execute(
                "INSERT INTO rewards (node_id, amount, source, timestamp) VALUES (?, ?, ?, ?)",
                (self.state.node_id, total_reward, "block+inference", int(time.time()))
            )
            self.db.commit()
            
            self.state.total_rewards += total_reward
            logger.info(f"💵 Earned {total_reward} NEXUS in rewards")
    
    def get_status(self) -> Dict:
        """Get node status"""
        return {
            "node_id": self.state.node_id,
            "wallet": self.state.wallet_address,
            "staked": self.state.staked_amount,
            "rewards": self.state.total_rewards,
            "blocks": self.state.blocks_mined,
            "inferences": self.state.inferences_run,
            "peers": len(self.state.peers),
            "synced": self.state.is_synced,
            "reputation": self.poi.get_reputation_score()
        }
    
    def generate_config(self) -> Dict:
        """Generate node configuration"""
        return {
            "node": {
                "id": self.state.node_id,
                "network": CONFIG["network_id"],
                "p2p": {
                    "port": CONFIG["p2p_port"],
                    "bootnodes": self.state.peers[:3]
                },
                "rpc": {
                    "port": CONFIG["rpc_port"],
                    "enabled": True
                }
            },
            "wallet": {
                "address": self.state.wallet_address,
                "min_stake": CONFIG["min_stake"]
            },
            "inference": {
                "enabled": True,
                "models": ["nexus-ai-small", "nexus-ai-medium"]
            }
        }


async def main():
    """Main entry point"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║   🦞 N E X U S   C H A I N   N O D E 🦞                 ║
    ║                                                           ║
    ║   Proof of Inference - AI-Native Blockchain              ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    # Create and start node
    node = NexusNode()
    
    # Create wallet (in production, use secure key management)
    node.wallet.create_wallet("nexus-node-" + node.state.node_id)
    
    print(f"\n� wallet: {node.state.wallet_address}")
    print(f"🔑 Node ID: {node.state.node_id}")
    
    # Print status
    print("\n" + "="*50)
    print("NODE STATUS")
    print("="*50)
    
    status = node.get_status()
    for k, v in status.items():
        print(f"  {k}: {v}")
    
    print("\n" + "="*50)
    
    # Save config
    config = node.generate_config()
    config_path = Path("nexus_node_config.json")
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
    
    print(f"\n✅ Config saved to: {config_path}")
    print("\n🚀 Node ready! Run with --start to begin mining.")
    
    # Start node (commented out for demo)
    # await node.start()


if __name__ == "__main__":
    asyncio.run(main())
