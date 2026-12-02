from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Actor:
    role: str
    identifier: str


@dataclass(frozen=True)
class Event:
    action: str
    at: datetime
    actor: str
    revision: int


@dataclass(frozen=True)
class RepairEvidence:
    revision: int
    submitted_by: str
    submitted_at: datetime
    notes: str
    reference: str


@dataclass(frozen=True)
class RepairDecision:
    revision: int
    reviewed_by: str
    reviewed_at: datetime
    approved: bool
    reason: str


@dataclass
class Incident:
    identifier: str
    title: str
    asset: str
    reporter: Actor
    reported_at: datetime
    status: str = field(init=False, default="Reported")
    contractor: str | None = field(init=False, default=None)
    deadline: datetime | None = field(init=False, default=None)
    acknowledged_at: datetime | None = field(init=False, default=None)
    escalated_at: datetime | None = field(init=False, default=None)
    repair_notes: str = field(init=False, default="")
    revision: int = field(init=False, default=0)
    closed_at: datetime | None = field(init=False, default=None)
    events: list[Event] = field(init=False, default_factory=list)
    _repair_history: list[RepairEvidence] = field(init=False, default_factory=list)
    _review_history: list[RepairDecision] = field(init=False, default_factory=list)

    @property
    def repair_history(self) -> tuple[RepairEvidence, ...]:
        return tuple(self._repair_history)

    @property
    def review_history(self) -> tuple[RepairDecision, ...]:
        return tuple(self._review_history)

    def __post_init__(self):
        self._require_role(self.reporter, "reporter")
        self._require_time(self.reported_at)
        if not all(value.strip() for value in (self.identifier, self.title, self.asset)):
            raise ValueError("Incident ID, title and asset are required.")
        self._record("reported", self.reported_at, self.reporter.identifier)

    def assign(self, actor: Actor, contractor: str, at: datetime):
        self._require_role(actor, "dispatcher")
        self._require_status("Reported")
        self._require_time(at)
        if not contractor.strip():
            raise ValueError("An assigned contractor is required.")
        self.contractor = contractor
        self.deadline = at + timedelta(hours=2)
        self.status = "Assigned"
        self._record("assigned", at, actor.identifier)

    def scan_overdue(self, at: datetime) -> bool:
        self._require_time(at)
        return self.status == "Assigned" and self._record_overdue(at)

    def acknowledge(self, actor: Actor, at: datetime):
        self._require_contractor(actor)
        self._require_status("Assigned")
        self._require_time(at)
        self._record_overdue(at)
        self.acknowledged_at = at
        self.status = "Acknowledged"
        self._record("acknowledged", at, actor.identifier)

    def submit_repair(self, actor: Actor, notes: str, at: datetime, *, reference: str = ""):
        self._require_contractor(actor)
        self._require_status("Acknowledged")
        self._require_time(at)
        if not notes.strip():
            raise ValueError("Repair notes are required.")
        evidence = RepairEvidence(self.revision + 1, actor.identifier, at, notes.strip(), reference.strip())
        self._repair_history.append(evidence)
        self.repair_notes = evidence.notes
        self.revision = evidence.revision
        self.status = "Supervisor review"
        self._record("repair submitted", at, actor.identifier)

    def review(self, actor: Actor, revision: int, approved: bool, at: datetime, *, reason: str = ""):
        self._require_role(actor, "supervisor")
        self._require_status("Supervisor review")
        self._require_time(at)
        if revision != self.revision:
            raise ValueError("Review the current repair revision.")
        evidence = self._repair_history[-1]
        if actor.identifier.casefold() == evidence.submitted_by.casefold():
            raise PermissionError("The repair requires an independent supervisor.")
        decision = RepairDecision(revision, actor.identifier, at, approved, reason.strip())
        self._review_history.append(decision)
        self.closed_at = at if approved else None
        self.status = "Closed" if approved else "Acknowledged"
        action = "closed" if approved else "repair returned"
        self._record(action, at, actor.identifier)

    def _record_overdue(self, at: datetime) -> bool:
        if self.deadline is None or at <= self.deadline or self.escalated_at is not None:
            return False
        self.escalated_at = at
        self._record("SLA escalated", at, "demo scheduler")
        return True

    def _require_time(self, at: datetime):
        if at.utcoffset() is None:
            raise ValueError("Use a timezone-aware timestamp.")
        if self.events and at < self.events[-1].at:
            raise ValueError("Event time cannot move backward.")

    @staticmethod
    def _require_role(actor: Actor, role: str):
        if actor.role != role:
            raise PermissionError(f"This action requires the {role} role.")

    def _require_contractor(self, actor: Actor):
        self._require_role(actor, "contractor")
        if actor.identifier != self.contractor:
            raise PermissionError("This action requires the assigned contractor.")

    def _require_status(self, status: str):
        if self.status != status:
            raise ValueError(f"This action requires the {status} state.")

    def _record(self, action: str, at: datetime, actor: str):
        self.events.append(Event(action, at, actor, self.revision))
