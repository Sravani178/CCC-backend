from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select

from app.database.db import get_session, init_db
from app.database.models import MetricSnapshot
from app.utils.logger import logger


class HistoryStore:
    """
    Stores engineering dashboard snapshots.

    The app default uses the database. Passing a custom storage path is not
    needed by application code, but the JSON helpers remain for simple scripts.
    """

    def __init__(self, storage_path: str | Path = "storage/metrics"):
        self.storage_path = Path(storage_path)
        self.use_database = str(self.storage_path).replace("\\", "/") == "storage/metrics"

        if self.use_database:
            init_db()
            return

        self.storage_path.mkdir(parents=True, exist_ok=True)

    def save_snapshot(self, owner: str, repo: str | None = None, metrics: dict | None = None):
        if metrics is None and isinstance(owner, dict):
            metrics = owner
            owner = "unknown"
            repo = "unknown"

        repo = repo or "unknown"
        metrics = metrics or {}
        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "repository": {
                "owner": owner,
                "name": repo,
            },
            "signals": {
                "github": metrics,
            },
        }

        if self.use_database:
            with get_session() as session:
                session.add(MetricSnapshot(
                    timestamp=datetime.fromisoformat(snapshot["timestamp"]),
                    owner=owner,
                    repo=repo,
                    payload=snapshot,
                ))
            logger.info("Snapshot saved -> database")
            return None

        filename = datetime.now().strftime("%Y-%m-%dT%H-%M-%S-%f") + ".json"
        filepath = self.storage_path / filename
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(snapshot, file, indent=4)
        logger.info(f"Snapshot saved -> {filepath}")
        return filepath

    def load_latest(self) -> dict[str, Any] | None:
        if self.use_database:
            with get_session() as session:
                row = session.scalars(
                    select(MetricSnapshot).order_by(MetricSnapshot.timestamp.desc())
                ).first()
                if not row:
                    logger.warning("No snapshots available.")
                    return None
                return row.payload

        files = sorted(self.storage_path.glob("*.json"))
        if not files:
            logger.warning("No snapshots available.")
            return None
        with open(files[-1], encoding="utf-8") as file:
            return json.load(file)

    def load_previous(self) -> dict[str, Any] | None:
        if self.use_database:
            with get_session() as session:
                rows = session.scalars(
                    select(MetricSnapshot)
                    .order_by(MetricSnapshot.timestamp.desc())
                    .limit(2)
                ).all()
                if len(rows) < 2:
                    logger.warning("Previous snapshot unavailable.")
                    return None
                return rows[1].payload

        files = sorted(self.storage_path.glob("*.json"))
        if len(files) < 2:
            logger.warning("Previous snapshot unavailable.")
            return None
        with open(files[-2], encoding="utf-8") as file:
            return json.load(file)

    def load_all(self) -> list[dict[str, Any]]:
        if self.use_database:
            with get_session() as session:
                rows = session.scalars(
                    select(MetricSnapshot).order_by(MetricSnapshot.timestamp)
                ).all()
                return [
                    row.payload
                    for row in rows
                ]

        snapshots = []
        for file in sorted(self.storage_path.glob("*.json")):
            with open(file, encoding="utf-8") as snapshot_file:
                snapshots.append(json.load(snapshot_file))
        return snapshots

    def snapshot_count(self) -> int:
        if self.use_database:
            return len(self.load_all())
        return len(list(self.storage_path.glob("*.json")))

    def clear(self) -> None:
        if self.use_database:
            with get_session() as session:
                session.execute(delete(MetricSnapshot))
            logger.info("Snapshot history cleared.")
            return

        for file in self.storage_path.glob("*.json"):
            file.unlink()
        logger.info("Snapshot history cleared.")
