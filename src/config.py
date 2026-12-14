# src/config.py
import os
from dataclasses import dataclass


@dataclass
class Config:
    smart_contract_mode: str = os.getenv("SMART_CONTRACT_MODE", "stub")
    smart_contract_api_url: str = os.getenv("SMART_CONTRACT_API_URL", "")
    smart_contract_address: str = os.getenv("SMART_CONTRACT_ADDRESS", "")
    smart_contract_chain_id: str = os.getenv("SMART_CONTRACT_CHAIN_ID", "")
    smart_contract_api_token: str = os.getenv("SMART_CONTRACT_API_TOKEN", "")

