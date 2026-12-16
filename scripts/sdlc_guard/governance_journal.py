"""Append-only evidence for the interactive route CLI."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import uuid

from . import governance_evidence, route_state

MAX_EVENT = 16 * 1024
MAX_JOURNAL = 8 * 1024 * 1024
MAX_SEQUENCE = 999999
MAX_ANCHOR_BYTES = 1024
CLOSE_EVENT_RESERVE = 2
ANCHOR_NAME = "retention-anchor.json"
EVENT_NAME = re.compile(r"[0-9]{6}\.json")
REASONS = ("framework_path", "schema_change", "docs_only", "manual_override")
GATES = ("checkpoint", "gate-1", "gate-2", "gate-3")
DECISIONS = ("approved", "denied", "withdrawn")
BANGKOK = timezone(timedelta(hours=7))


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(_encode(value)).hexdigest()


def journal_path(root):
    return route_state.route_file(root).parent / "governance"


def _safe_directory(directory):
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError("invalid governance journal directory")


@contextmanager
def _lock(directory):
    _safe_directory(directory)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = directory / ".lock"
    try:
        lock.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise ValueError("governance journal is busy or has an incomplete operation") from exc
    try:
        yield
    finally:
        lock.rmdir()


def _load_anchor(directory):
    path = directory / ANCHOR_NAME
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_ANCHOR_BYTES:
        raise ValueError("invalid governance retention anchor")
    with path.open("rb") as stream:
        encoded = stream.read(MAX_ANCHOR_BYTES + 1)
    if len(encoded) > MAX_ANCHOR_BYTES:
        raise ValueError("invalid governance retention anchor")
    anchor = json.loads(encoded)
    if (not isinstance(anchor, dict)
            or set(anchor) != {"version", "sequence", "event_hash", "checkout_id"}
            or anchor["version"] != 1
            or type(anchor["sequence"]) is not int
            or not 1 <= anchor["sequence"] <= 999999
            or not isinstance(anchor["event_hash"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", anchor["event_hash"])
            or not isinstance(anchor["checkout_id"], str)
            or not re.fullmatch(r"[0-9a-f]{32}", anchor["checkout_id"])):
        raise ValueError("invalid governance retention anchor")
    return anchor


def _read(directory, cutoff=None):
    anchor = _load_anchor(directory)
    previous = anchor["event_hash"] if anchor else None
    checkout_id = anchor["checkout_id"] if anchor else None
    count = anchor["sequence"] if anchor else 0
    total = len(_encode(anchor)) if anchor else 0
    active = None
    pending = None
    expired_prefix = anchor
    prefix_open = cutoff is not None
    latest_in_run = None
    names = []
    for path in directory.iterdir():
        if EVENT_NAME.fullmatch(path.name):
            metadata = path.lstat()
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_EVENT:
                raise ValueError("invalid governance journal event file")
            if int(path.stem) > count:
                names.append(path)
            else:
                total += metadata.st_size
            if len(names) > MAX_JOURNAL // 128 or total > MAX_JOURNAL:
                raise ValueError("governance journal exceeds its storage limit")
        elif path.name not in {".lock", ANCHOR_NAME}:
            raise ValueError("governance journal contains an incomplete operation")
    for count, path in enumerate(sorted(names), start=count + 1):
        if path.name != f"{count:06}.json" or not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("governance journal sequence is incomplete")
        with path.open("rb") as stream:
            encoded = stream.read(min(MAX_EVENT, MAX_JOURNAL - total) + 1)
        total += len(encoded)
        if len(encoded) > MAX_EVENT or total > MAX_JOURNAL:
            raise ValueError("governance journal exceeds its byte limit")
        event = json.loads(encoded)
        if not isinstance(event, dict):
            raise ValueError("invalid governance journal event")
        event_hash = event.pop("event_hash", None)
        if (event.get("version") != 1 or event.get("sequence") != count
                or event.get("previous_hash") != previous or digest(event) != event_hash):
            raise ValueError("governance journal hash chain is incomplete")
        previous = event_hash
        if prefix_open:
            try:
                recorded = datetime.fromisoformat(event["timestamp"])
                if recorded.utcoffset() is None:
                    raise ValueError
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("invalid governance journal timestamp") from exc
            latest_in_run = max(latest_in_run, recorded) if latest_in_run else recorded
        if event.get("phase") == "pending" and pending is None:
            event_checkout = event.get("checkout_id")
            if (not isinstance(event_checkout, str)
                    or not re.fullmatch(r"[0-9a-f]{32}", event_checkout)
                    or (checkout_id is not None and checkout_id != event_checkout)):
                raise ValueError("governance journal checkout identity is inconsistent")
            checkout_id = event_checkout
            pending = (event_hash, event)
        elif (event.get("phase") == "committed" and pending
              and event.get("pending_hash") == pending[0]
              and event.get("run_id") == pending[1].get("run_id")):
            operation = pending[1]
            action = operation.get("action")
            if action == "init" and active is None:
                active = {**operation, "latest_gate_decisions": {}}
            elif (active is None or operation.get("run_id") != active["run_id"]
                  or operation.get("before") != active["after"]
                  or action not in {"approve", "stage", "clear"}):
                raise ValueError("governance journal run is incomplete")
            if action == "clear":
                active = None
                if prefix_open and latest_in_run < cutoff:
                    expired_prefix = {"version": 1, "sequence": count,
                                      "event_hash": event_hash, "checkout_id": checkout_id}
                    latest_in_run = None
                else:
                    prefix_open = False
            else:
                active["after"] = operation["after"]
                gate_entry = operation.get("gate_decision")
                if gate_entry is not None:
                    if (not isinstance(gate_entry, dict) or gate_entry.get("gate") not in GATES
                            or gate_entry.get("decision") not in DECISIONS):
                        raise ValueError("invalid governance gate decision")
                    latest = active["latest_gate_decisions"]
                    gate = gate_entry["gate"]
                    decision = gate_entry["decision"]
                    last_negative = latest.get(gate, {}).get("last_negative_sequence", 0)
                    latest[gate] = {
                        "decision": decision,
                        "sequence": count,
                        "last_negative_sequence": count if decision != "approved" else last_negative,
                    }
            pending = None
        else:
            raise ValueError("governance journal transaction is incomplete")
    if pending:
        raise ValueError("governance journal has an uncommitted operation")
    return count, previous, total, active, checkout_id, expired_prefix


def cleanup(root, retention_days, *, now=None):
    """Prune a validated prefix of closed runs under the writer lock."""
    directory = journal_path(root)
    _safe_directory(directory)
    if not directory.is_dir():
        return 0
    cutoff = (now or datetime.now(timezone.utc)) - timedelta(days=retention_days)
    with _lock(directory):
        *_, expired_prefix = _read(directory, cutoff)
        if expired_prefix is None:
            return 0
        if expired_prefix != _load_anchor(directory):
            _atomic_write(directory, directory / ANCHOR_NAME, _encode(expired_prefix), replace=True)
        if os.name == "posix":
            descriptor = os.open(directory, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        removed = 0
        for path in directory.iterdir():
            if EVENT_NAME.fullmatch(path.name) and int(path.stem) <= expired_prefix["sequence"]:
                path.unlink()
                removed += 1
        return removed


def _atomic_write(directory, destination, contents, *, replace=False):
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".event-", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        if destination.is_symlink() or (destination.exists() and not replace):
            raise ValueError("will not replace governance journal history")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def _event(sequence, previous, run_id, phase, **payload):
    event = {
        "version": 1, "sequence": sequence, "previous_hash": previous,
        "run_id": run_id, "phase": phase,
        "timestamp": datetime.now(BANGKOK).isoformat(timespec="seconds"),
        **payload,
    }
    event["event_hash"] = digest(event)
    return event


def _route_values(route):
    return {
        "route_hash": digest(route),
        "stage": route["stage"] if route else None,
        "role_hash": digest(route["active_role"]) if route else None,
    }


def route_requirements(work_type, tier, requested_risk):
    """Apply Constitution §1 risk and gate mapping for operator-selected routes."""
    risk = requested_risk or ("medium" if tier == "standard" else "high")
    if work_type == "framework_change":
        expected_tier, gates = "framework", ("gate-2",)
    elif work_type in {"new_feature", "api_schema_change"}:
        expected_tier, gates = "high_risk", ("gate-1", "gate-2")
    elif work_type in {"bug_fix", "config_data_change"} and risk == "high":
        expected_tier, gates = "high_risk", ("gate-2",)
    elif work_type in {"bug_fix", "config_data_change", "test_or_docs_only"}:
        expected_tier, gates = "standard", ("checkpoint",)
    else:
        raise ValueError("tracked route requires an enumerated work type")
    if tier != expected_tier or (expected_tier != "standard" and risk != "high"):
        raise ValueError(f"route conflict: {work_type} requires tier={expected_tier} and "
                         f"gates={','.join(gates)} for the selected scope")
    return list(gates)


def _current_branch(root, head):
    ref = governance_evidence._git(root, "rev-parse", "--symbolic-full-name", "HEAD").decode("utf-8")
    if ref.startswith("refs/heads/"):
        return ref.removeprefix("refs/heads/")
    if ref == "HEAD":
        return head[:12]
    raise ValueError("Git branch identity unavailable for governance snapshot")


def _snapshot(root, route, artifacts, reason_code, requested_risk):
    work_type = route["work_type"]
    required_gates = route_requirements(work_type, route["tier"], requested_risk)
    docs = governance_evidence.capture_documents(root, route["work_id"], artifacts)
    if docs["head"] != route["base_sha"]:
        raise ValueError("route baseline differs from checkout HEAD")
    if _current_branch(root, docs["head"]) != route["branch"]:
        raise ValueError("route branch differs from checkout branch")
    return {
        **docs, "work_id": route["work_id"], "work_type": work_type,
        "tier": route["tier"], "requested_risk": requested_risk,
        "required_prebuild_gates": required_gates,
        "source": "human_selected", "reason_code": reason_code,
        "branch_fingerprint": digest(route["branch"]),
        "scope_hash": digest([route["allowed_write_globs"], route["target_checkout"],
                              route["project_pack"], artifacts]),
        "artifacts": artifacts,
    }


def change(root, action, before, after, mutate, *, reason_code=None, artifacts=(),
           requested_risk=None, gate=None, reference=None, decision=None):
    """Write a pending event, perform the route mutation, then commit the event."""
    directory = journal_path(root)
    opted_in = reason_code is not None
    if not opted_in and not directory.exists() and not directory.is_symlink():
        if gate:
            raise ValueError("explicit gate evidence requires a tracked route")
        return mutate(), None

    with _lock(directory):
        sequence, previous, total, active, checkout_id, _ = _read(directory)
        if route_state.load(root) != before:
            raise ValueError("active route changed before the journal lock was acquired")
        if opted_in:
            if active is not None:
                raise ValueError("close the tracked route before starting a new run")
            snapshot = _snapshot(root, after, sorted(artifacts), reason_code, requested_risk)
            run_id = uuid.uuid4().hex
            checkout_id = checkout_id or uuid.uuid4().hex
            fields = {"snapshot": snapshot, "snapshot_id": digest(snapshot)}
        elif active is None:
            if gate:
                raise ValueError("explicit gate evidence requires a tracked route")
            return mutate(), None
        else:
            if _route_values(before) != active["after"]:
                raise ValueError("active route and journal disagree")
            if action == "init":
                raise ValueError("close the tracked route before starting a new run")
            run_id = active["run_id"]
            checkout_id = active["checkout_id"]
            fields = {"snapshot_id": active["snapshot_id"]}
            if gate:
                snapshot = active["snapshot"]
                _validate_gate(root, snapshot, active["latest_gate_decisions"], gate, decision)
                if _gate_exists(directory, run_id, gate, reference, decision):
                    raise ValueError("duplicate gate decision")
                fields["gate_decision"] = {
                    "gate": gate, "status": "recorded", "decision": decision,
                    "scope_hash": snapshot["scope_hash"],
                    "reference_hash": hashlib.sha256(reference.encode("utf-8")).hexdigest(),
                }

        pending = _event(sequence + 1, previous, run_id, "pending",
                         checkout_id=checkout_id, action=action, before=_route_values(before),
                         after=_route_values(after), **fields)
        committed = _event(sequence + 2, pending["event_hash"], run_id, "committed",
                           pending_hash=pending["event_hash"])
        first, second = _encode(pending), _encode(committed)
        reserve = 0 if action == "clear" else CLOSE_EVENT_RESERVE
        if sequence + 2 + reserve > MAX_SEQUENCE:
            raise ValueError("governance journal sequence exhausted or reserved for closing")
        anchor = _load_anchor(directory)
        anchor_reserve = MAX_ANCHOR_BYTES - (len(_encode(anchor)) if anchor else 0)
        if (max(len(first), len(second)) > MAX_EVENT
                or total + len(first) + len(second) + reserve * MAX_EVENT + anchor_reserve > MAX_JOURNAL):
            raise ValueError("governance journal is full or remaining capacity is reserved for closing")
        _atomic_write(directory, directory / f"{sequence + 1:06}.json", first)
        result = mutate()
        if route_state.load(root) != after:
            raise ValueError("route mutation did not match the pending journal event")
        _atomic_write(directory, directory / f"{sequence + 2:06}.json", second)
        return result, fields["snapshot_id"]


def _validate_gate(root, snapshot, latest, gate, decision):
    required = route_requirements(snapshot["work_type"], snapshot["tier"], snapshot["requested_risk"])
    if gate not in [*required, "gate-3"]:
        raise ValueError("gate does not belong to the recorded route")
    if decision != "approved":
        # Negative decisions concern the original snapshot, including after drift.
        return
    docs = governance_evidence.capture_documents(root, snapshot["work_id"], snapshot["artifacts"])
    if docs["head"] != snapshot["head"] or docs["documents"] != snapshot["documents"]:
        raise ValueError("governance snapshot is stale")
    if digest(_current_branch(root, docs["head"])) != snapshot["branch_fingerprint"]:
        raise ValueError("governance snapshot branch is stale")
    earlier = required if gate == "gate-3" else required[:required.index(gate)]
    invalidated_after = 0
    for prerequisite in earlier:
        entry = latest.get(prerequisite)
        if entry is None or entry["decision"] != "approved":
            raise ValueError(f"{prerequisite} must have a current approval before {gate}")
        # Reapproving an upstream gate does not erase a negative decision.
        if entry["sequence"] <= invalidated_after:
            raise ValueError(f"{prerequisite} needs a fresh approval after an upstream gate reversal")
        invalidated_after = max(invalidated_after, entry["last_negative_sequence"])


def _gate_exists(directory, run_id, gate, reference, decision):
    anchor = _load_anchor(directory)
    boundary = anchor["sequence"] if anchor else 0
    reference_hash = hashlib.sha256(reference.encode("utf-8")).hexdigest()
    for path in directory.iterdir():
        if not EVENT_NAME.fullmatch(path.name) or int(path.stem) <= boundary:
            continue
        with path.open("rb") as stream:
            event = json.loads(stream.read(MAX_EVENT))
        previous = event.get("gate_decision", {})
        if (event.get("run_id") == run_id and previous.get("gate") == gate
                and previous.get("reference_hash") == reference_hash
                and previous.get("decision") == decision):
            return True
    return False
