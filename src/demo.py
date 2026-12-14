import logging
from src.models import Task
from src.robot_agent import RobotNode
from src.smart_contract.factory import create_smart_contract_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    contract = create_smart_contract_client()

    tasks = [
        Task(task_id="T1", description="Перевозка груза А", energy_required=160.0, time_required=120.0),
        Task(task_id="T2", description="Осмотр контрольной точки", energy_required=90.0, time_required=70.0),
        Task(task_id="T3", description="Доставка комплектующих", energy_required=140.0, time_required=100.0),
    ]

    robots = [
        RobotNode(robot_id="R1", battery_energy=250.0, speed_factor=1.3, contract=contract),
        RobotNode(robot_id="R2", battery_energy=240.0, speed_factor=1.1, contract=contract),
        RobotNode(robot_id="R3", battery_energy=230.0, speed_factor=1.0, contract=contract),
    ]

    round_id = "ROUND_001"
    contract.start_round(round_id, tasks)

    # Итерации согласования CBAA: роботы сверяются с журналом контракта и разрешают конфликты
    for step in range(1, len(tasks) + 1):
        logger.info("--- Итерация согласования %d ---", step)
        # Имитируем одновременную подачу ставок в начале раунда (сначала R2, затем R1 перебивает)
        order = [robots[1], robots[0], robots[2]] if step == 1 else robots
        for robot in order:
            robot.participate_in_auction(round_id, tasks)

    final_assignments = contract.close_round(round_id)

    logger.info("=== ИТОГИ АУКЦИОНА В СМАРТ-КОНТРАКТЕ ===")
    task_map = {t.task_id: t for t in tasks}
    robot_map = {r.robot_id: r for r in robots}

    for task_id, assignment in final_assignments.items():
        logger.info("Задача %s -> Робот %s (ставка = %.4f)", task_id, assignment.robot_id, assignment.bid_value)
        robot = robot_map[assignment.robot_id]
        robot.execute_and_report(round_id, task_map[task_id])


if __name__ == "__main__":
    main()

