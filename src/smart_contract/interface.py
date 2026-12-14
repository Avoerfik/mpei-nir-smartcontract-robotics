from abc import ABC, abstractmethod
from typing import Dict
from src.models import Assignment, Bid, CompletionReport, Task


class SmartContractInterface(ABC):
    @abstractmethod
    def start_round(self, round_id: str, tasks: list[Task]) -> None:
        """Инициализация раунда аукциона с набором доступных задач."""
        pass

    @abstractmethod
    def submit_bid(self, bid: Bid) -> bool:
        """Приём подписанной заявки от робота и пересчёт конфликтов по CBAA."""
        pass

    @abstractmethod
    def get_assignments(self, round_id: str) -> Dict[str, Assignment]:
        """Получение текущих победителей (task_id -> Assignment)."""
        pass

    @abstractmethod
    def close_round(self, round_id: str) -> Dict[str, Assignment]:
        """Закрытие раунда: назначения становятся окончательными."""
        pass

    @abstractmethod
    def report_completion(self, report: CompletionReport) -> bool:
        """Регистрация отчёта о выполнении задачи роботом-победителем."""
        pass

