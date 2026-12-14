import hashlib
import logging
from src.models import Bid, CompletionReport, Task
from src.smart_contract.interface import SmartContractInterface

logger = logging.getLogger(__name__)


class RobotNode:
    def __init__(
        self,
        robot_id: str,
        battery_energy: float,
        speed_factor: float,
        contract: SmartContractInterface,
        alpha: float = 0.5,
    ):
        self.robot_id = robot_id
        self.battery_energy = battery_energy
        self.speed_factor = speed_factor
        self.contract = contract
        self.alpha = alpha
        self.private_secret = f"secret_key_{robot_id}"

    def _sign(self, payload: str) -> str:
        digest = hashlib.sha256(f"{self.private_secret}:{payload}".encode()).hexdigest()[:12]
        return f"sig_{self.robot_id}_{digest}"

    def calculate_bid(self, task: Task) -> float | None:
        # Проверка допуска: хватает ли заряда на выполнение задачи
        estimated_energy = task.energy_required / self.speed_factor
        if estimated_energy > self.battery_energy:
            return None

        estimated_time = task.time_required / self.speed_factor

        # Нормировка по единым масштабам (250 Дж и 150 с)
        e_norm = min(estimated_energy / 250.0, 1.0)
        t_norm = min(estimated_time / 150.0, 1.0)

        cost = self.alpha * e_norm + (1.0 - self.alpha) * t_norm
        bid_value = round(max(0.0, 1.0 - cost), 4)
        return bid_value

    def participate_in_auction(self, round_id: str, tasks: list[Task]) -> None:
        current_assignments = self.contract.get_assignments(round_id)

        # Проверяем, не назначена ли уже задача этому роботу
        for assignment in current_assignments.values():
            if assignment.robot_id == self.robot_id:
                return

        # Оцениваем все допустимые задачи и сортируем по убыванию выгоды
        candidates: list[tuple[float, Task]] = []
        for task in tasks:
            bid_val = self.calculate_bid(task)
            if bid_val is None:
                continue

            current_winner = current_assignments.get(task.task_id)
            if current_winner is None or bid_val > current_winner.bid_value:
                candidates.append((bid_val, task))

        candidates.sort(key=lambda item: item[0], reverse=True)

        # Подаём заявку на лучшую доступную задачу; если уступили — пробуем следующую
        for bid_val, task in candidates:
            signature = self._sign(f"{round_id}:{task.task_id}:{bid_val}")
            bid = Bid(
                round_id=round_id,
                robot_id=self.robot_id,
                task_id=task.task_id,
                value=bid_val,
                signature=signature,
            )
            logger.info("[%s] Отправляю ставку на %s: %.4f", self.robot_id, task.task_id, bid_val)
            won = self.contract.submit_bid(bid)
            if won:
                break

    def execute_and_report(self, round_id: str, task: Task) -> None:
        # Списание затраченной энергии и отправка отчёта в смарт-контракт
        spent_energy = task.energy_required / self.speed_factor
        self.battery_energy = max(0.0, self.battery_energy - spent_energy)

        signature = self._sign(f"done:{round_id}:{task.task_id}")
        report = CompletionReport(
            round_id=round_id,
            robot_id=self.robot_id,
            task_id=task.task_id,
            signature=signature,
        )
        self.contract.report_completion(report)

