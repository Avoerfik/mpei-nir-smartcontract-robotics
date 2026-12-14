# src/smart_contract/http_client.py
import logging
from typing import Dict
import requests
from src.models import Assignment, Bid, CompletionReport, Task
from src.smart_contract.interface import SmartContractInterface

logger = logging.getLogger(__name__)


class HttpSmartContractClient(SmartContractInterface):
    def __init__(self, api_url: str, contract_address: str, api_token: str):
        self.api_url = api_url.rstrip("/")
        self.contract_address = contract_address
        self.headers = {"Authorization": f"Bearer {api_token}", "Content-Type": "application/json"}

    def start_round(self, round_id: str, tasks: list[Task]) -> None:
        payload = {"round_id": round_id, "tasks": [t.__dict__ for t in tasks]}
        requests.post(f"{self.api_url}/rounds/start", json=payload, headers=self.headers, timeout=10).raise_for_status()

    def submit_bid(self, bid: Bid) -> bool:
        resp = requests.post(f"{self.api_url}/rounds/bid", json=bid.__dict__, headers=self.headers, timeout=10)
        resp.raise_for_status()
        return bool(resp.json().get("accepted", False))

    def get_assignments(self, round_id: str) -> Dict[str, Assignment]:
        resp = requests.get(f"{self.api_url}/rounds/{round_id}/assignments", headers=self.headers, timeout=10)
        resp.raise_for_status()
        raw = resp.json().get("assignments", {})
        return {k: Assignment(**v) for k, v in raw.items()}

    def close_round(self, round_id: str) -> Dict[str, Assignment]:
        resp = requests.post(f"{self.api_url}/rounds/{round_id}/close", headers=self.headers, timeout=10)
        resp.raise_for_status()
        raw = resp.json().get("assignments", {})
        return {k: Assignment(**v) for k, v in raw.items()}

    def report_completion(self, report: CompletionReport) -> bool:
        resp = requests.post(f"{self.api_url}/rounds/report", json=report.__dict__, headers=self.headers, timeout=10)
        resp.raise_for_status()
        return bool(resp.json().get("recorded", False))

