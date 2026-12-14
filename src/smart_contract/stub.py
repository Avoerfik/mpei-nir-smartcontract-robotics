import json
import logging
from pathlib import Path
from typing import Dict
from src.models import Assignment, AuctionRoundState, Bid, CompletionReport, Task
from src.smart_contract.interface import SmartContractInterface

logger = logging.getLogger(__name__)


class StubSmartContractClient(SmartContractInterface):
    def __init__(self, registry_path: str = "local_registry/auction_registry.json"):
        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.rounds: Dict[str, AuctionRoundState] = {}
        self.round_tasks: Dict[str, Dict[str, Task]] = {}

    def _verify_signature(self, robot_id: str, signature: str) -> bool:
        # Проверка формата подписи узла блокчейна (в реальной сети — ecrecover)
        expected_prefix = f"sig_{robot_id}_"
        return signature.startswith(expected_prefix)

    def _save_to_journal(self) -> None:
        data = {}
        for r_id, state in self.rounds.items():
            data[r_id] = {
                "round_id": state.round_id,
                "is_closed": state.is_closed,
                "bids": [b.__dict__ for b in state.bids],
                "assignments": {k: v.__dict__ for k, v in state.assignments.items()},
                "reports": [r.__dict__ for r in state.reports],
            }
        self.registry_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def start_round(self, round_id: str, tasks: list[Task]) -> None:
        self.rounds[round_id] = AuctionRoundState(round_id=round_id)
        self.round_tasks[round_id] = {t.task_id: t for t in tasks}
        logger.info("[CONTRACT] Раунд %s открыт. Задач: %d", round_id, len(tasks))
        self._save_to_journal()

    def submit_bid(self, bid: Bid) -> bool:
        state = self.rounds.get(bid.round_id)
        if not state or state.is_closed:
            logger.warning("[CONTRACT] Отклонено: раунд %s неактивен", bid.round_id)
            return False

        if not self._verify_signature(bid.robot_id, bid.signature):
            logger.warning("[CONTRACT] Отклонено: неверная подпись от %s", bid.robot_id)
            return False

        if bid.task_id not in self.round_tasks[bid.round_id]:
            logger.warning("[CONTRACT] Отклонено: неизвестная задача %s", bid.task_id)
            return False

        # Защита от двойного назначения: робот не может занять вторую задачу, если уже лидирует в другой
        for assigned_task, assignment in state.assignments.items():
            if assignment.robot_id == bid.robot_id and assigned_task != bid.task_id:
                logger.info(
                    "[CONTRACT] Робот %s уже лидирует по %s, заявка на %s отклонена",
                    bid.robot_id, assigned_task, bid.task_id,
                )
                return False

        state.bids.append(bid)
        current_winner = state.assignments.get(bid.task_id)

        # Разрешение конфликта по правилам CBAA: побеждает большая ставка; при равенстве — меньший ID
        is_better = False
        if current_winner is None:
            is_better = True
        elif bid.value > current_winner.bid_value:
            is_better = True
        elif bid.value == current_winner.bid_value and bid.robot_id < current_winner.robot_id:
            is_better = True

        if is_better:
            state.assignments[bid.task_id] = Assignment(
                robot_id=bid.robot_id,
                task_id=bid.task_id,
                bid_value=bid.value,
            )
            logger.info(
                "[CONTRACT] Новое предварительное назначение: %s -> %s (ставка=%.4f)",
                bid.robot_id, bid.task_id, bid.value,
            )
        else:
            logger.info(
                "[CONTRACT] Ставка %s (%.4f) на %s уступила текущему лидеру %s (%.4f)",
                bid.robot_id, bid.value, bid.task_id,
                current_winner.robot_id, current_winner.bid_value,
            )

        self._save_to_journal()
        return is_better

    def get_assignments(self, round_id: str) -> Dict[str, Assignment]:
        state = self.rounds.get(round_id)
        return dict(state.assignments) if state else {}

    def close_round(self, round_id: str) -> Dict[str, Assignment]:
        state = self.rounds[round_id]
        state.is_closed = True
        logger.info("[CONTRACT] Раунд %s закрыт. Назначения зафиксированы.", round_id)
        self._save_to_journal()
        return dict(state.assignments)

    def report_completion(self, report: CompletionReport) -> bool:
        state = self.rounds.get(report.round_id)
        if not state or not state.is_closed:
            logger.warning("[CONTRACT] Отчёт отклонён: раунд ещё не закрыт")
            return False

        if not self._verify_signature(report.robot_id, report.signature):
            logger.warning("[CONTRACT] Отчёт отклонён: неверная подпись %s", report.robot_id)
            return False

        assignment = state.assignments.get(report.task_id)
        if not assignment or assignment.robot_id != report.robot_id:
            logger.warning(
                "[CONTRACT] Отчёт отклонён: %s не является исполнителем %s",
                report.robot_id, report.task_id,
            )
            return False

        state.reports.append(report)
        self.round_tasks[report.round_id][report.task_id].completed = True
        logger.info("[CONTRACT] Зарегистрировано выполнение: %s завершил %s", report.robot_id, report.task_id)
        self._save_to_journal()
        return True

