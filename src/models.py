from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class Task:
    task_id: str
    description: str
    energy_required: float
    time_required: float
    completed: bool = False


@dataclass
class Bid:
    round_id: str
    robot_id: str
    task_id: str
    value: float
    signature: str


@dataclass
class Assignment:
    robot_id: str
    task_id: str
    bid_value: float


@dataclass
class CompletionReport:
    round_id: str
    robot_id: str
    task_id: str
    signature: str
    status: str = "COMPLETED"


@dataclass
class AuctionRoundState:
    round_id: str
    is_closed: bool = False
    bids: list[Bid] = field(default_factory=list)
    assignments: Dict[str, Assignment] = field(default_factory=dict)  # task_id -> Assignment
    reports: list[CompletionReport] = field(default_factory=list)

