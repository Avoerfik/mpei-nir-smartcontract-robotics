from src.config import Config
from src.smart_contract.http_client import HttpSmartContractClient
from src.smart_contract.interface import SmartContractInterface
from src.smart_contract.stub import StubSmartContractClient


def create_smart_contract_client(config: Config | None = None) -> SmartContractInterface:
    cfg = config or Config()
    if cfg.smart_contract_mode.lower() == "http" and cfg.smart_contract_api_url:
        return HttpSmartContractClient(
            api_url=cfg.smart_contract_api_url,
            contract_address=cfg.smart_contract_address,
            api_token=cfg.smart_contract_api_token,
        )
    return StubSmartContractClient()

