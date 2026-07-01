from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import Any

from sqlalchemy import select, update

from app.database.db import get_session, init_db
from app.database.models import DashboardCacheRecord
from app.utils.logger import logger


class DashboardCacheStore:
    """
    Stores complete dashboard responses for fast frontend reads.

    The app default uses the database. Passing a custom storage_dir preserves
    file-backed behavior for isolated tests.
    """

    def __init__(self, storage_dir: str | Path = "storage/dashboard"):
        self.storage_dir = Path(storage_dir)
        self.use_database = str(self.storage_dir).replace("\\", "/") == "storage/dashboard"

        if self.use_database:
            init_db()
            return

        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.latest_path = self.storage_dir / "latest.json"

    def save(self, dashboard: dict[str, Any]) -> Path | None:
        payload = {
            "cached_at": datetime.now().isoformat(),
            "payload": dashboard,
        }

        if self.use_database:
            with get_session() as session:
                session.execute(
                    update(DashboardCacheRecord).values(is_latest=False)
                )
                session.add(DashboardCacheRecord(
                    cached_at=datetime.fromisoformat(payload["cached_at"]),
                    payload=dashboard,
                    is_latest=True,
                ))
            logger.info("Dashboard cache saved -> database")
            return None

        timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S-%f")
        snapshot_path = self.storage_dir / f"{timestamp}.json"
        self._write_json(snapshot_path, payload)
        self._write_json(self.latest_path, payload)
        logger.info(f"Dashboard cache saved -> {self.latest_path}")
        return self.latest_path

    def load_latest(self) -> dict[str, Any] | None:
        if self.use_database:
            with get_session() as session:
                row = session.scalars(
                    select(DashboardCacheRecord)
                    .where(DashboardCacheRecord.is_latest.is_(True))
                    .order_by(DashboardCacheRecord.cached_at.desc())
                ).first()
                if not row:
                    return None
                return {
                    "cached_at": row.cached_at.isoformat(),
                    "payload": row.payload,
                }

        if not self.latest_path.exists():
            return None
        with open(self.latest_path, encoding="utf-8") as file:
            return json.load(file)

    def load_latest_payload(self) -> dict[str, Any] | None:
        latest = self.load_latest()
        if not latest:
            return None
        return latest.get("payload")

    def is_fresh(self, ttl_seconds: int) -> bool:
        latest = self.load_latest()
        if not latest:
            return False

        cached_at = latest.get("cached_at")
        if not cached_at:
            return False

        cached_time = datetime.fromisoformat(cached_at)
        return datetime.now() - cached_time <= timedelta(seconds=ttl_seconds)

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        temp_path = path.with_suffix(".tmp")
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
        temp_path.replace(path)
