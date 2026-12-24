import sqlite3
import uuid
import json
from datetime import datetime
from contextlib import contextmanager
from typing import List, Optional, Dict, Any


class GraphManager:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _db(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
        finally:
            conn.close()

    def _init_db(self):
        with self._db() as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS screens (
                    id TEXT PRIMARY KEY,
                    fingerprint TEXT NOT NULL,
                    ocr_text TEXT,
                    mode TEXT CHECK(mode IN ('full', 'collect', 'ignore')),
                    description TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS elements (
                    id TEXT PRIMARY KEY,
                    screen_id TEXT NOT NULL,
                    label TEXT,
                    rect TEXT,
                    type TEXT,
                    FOREIGN KEY (screen_id) REFERENCES screens(id) ON DELETE CASCADE
                )
            """)
            # Миграция: confidence добавляется к уже существующих БД без сброса данных.
            columns = {row[1] for row in conn.execute("PRAGMA table_info(elements)")}
            if "confidence" not in columns:
                conn.execute("ALTER TABLE elements ADD COLUMN confidence REAL")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_screens_fingerprint ON screens(fingerprint)"
            )
            conn.execute("""
                CREATE TABLE IF NOT EXISTS transitions (
                    id TEXT PRIMARY KEY,
                    from_screen_id TEXT NOT NULL,
                    to_screen_id TEXT NOT NULL,
                    element_id TEXT,
                    action_type TEXT,
                    FOREIGN KEY (from_screen_id) REFERENCES screens(id) ON DELETE CASCADE,
                    FOREIGN KEY (to_screen_id) REFERENCES screens(id) ON DELETE CASCADE,
                    FOREIGN KEY (element_id) REFERENCES elements(id) ON DELETE SET NULL
                )
            """)
            conn.commit()

    def add_screen(self, fingerprint: str, ocr_text: Optional[str] = None, mode: str = 'collect', description: Optional[str] = None) -> str:
        screen_id = str(uuid.uuid4())
        with self._db() as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO screens (id, fingerprint, ocr_text, mode, description) VALUES (?, ?, ?, ?, ?)",
                (screen_id, fingerprint, ocr_text, mode, description)
            )
            conn.commit()
        return screen_id

    def add_element(
        self,
        screen_id: str,
        label: str,
        rect: str,
        element_type: str,
        confidence: Optional[float] = None,
    ) -> str:
        element_id = str(uuid.uuid4())
        with self._db() as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO elements (id, screen_id, label, rect, type, confidence) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (element_id, screen_id, label, rect, element_type, confidence),
            )
            conn.commit()
        return element_id

    def add_transition(self, from_screen_id: str, to_screen_id: str, element_id: Optional[str], action_type: str) -> str:
        transition_id = str(uuid.uuid4())
        with self._db() as conn:
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO transitions (id, from_screen_id, to_screen_id, element_id, action_type) VALUES (?, ?, ?, ?, ?)",
                (transition_id, from_screen_id, to_screen_id, element_id, action_type)
            )
            conn.commit()
        return transition_id

    def apply_scan(
        self,
        fingerprint: str,
        ocr_text: str,
        elements: List[Dict[str, Any]],
        mode: str = "collect",
        description: Optional[str] = None,
        dry_run: bool = False,
        transition: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Применить результат одного скана одной транзакцией.

        `elements` — словари с ключами label, rect, type, confidence.
        `transition` — опционально {"from_screen_id", "to_screen_id", "element_id", "action_type"}.
        """
        if dry_run:
            return {
                "dry_run": True,
                "screen_created": None,
                "elements_added": 0,
                "transition_id": None,
                "would_add_elements": len(elements),
            }

        with self._db() as conn:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("BEGIN IMMEDIATE;")
            try:
                existing = conn.execute(
                    "SELECT id FROM screens WHERE fingerprint = ?", (fingerprint,)
                ).fetchone()
                if existing:
                    screen_id = existing["id"]
                    screen_created = False
                    conn.execute(
                        "UPDATE screens SET ocr_text = ?, mode = ? WHERE id = ?",
                        (ocr_text, mode, screen_id),
                    )
                    if description:
                        conn.execute(
                            "UPDATE screens SET description = ? WHERE id = ?",
                            (description, screen_id),
                        )
                else:
                    screen_id = str(uuid.uuid4())
                    screen_created = True
                    conn.execute(
                        "INSERT INTO screens (id, fingerprint, ocr_text, mode, description) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (screen_id, fingerprint, ocr_text, mode, description),
                    )

                elements_added = 0
                for element in elements:
                    label = str(element.get("label", ""))
                    rect = str(element.get("rect", ""))
                    element_type = str(element.get("type", "text"))
                    confidence = element.get("confidence")
                    duplicate = conn.execute(
                        "SELECT 1 FROM elements "
                        "WHERE screen_id = ? AND label = ? AND rect = ? AND type = ?",
                        (screen_id, label, rect, element_type),
                    ).fetchone()
                    if duplicate:
                        continue
                    conn.execute(
                        "INSERT INTO elements (id, screen_id, label, rect, type, confidence) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            str(uuid.uuid4()),
                            screen_id,
                            label,
                            rect,
                            element_type,
                            confidence,
                        ),
                    )
                    elements_added += 1

                transition_id = None
                if transition:
                    transition_id = str(uuid.uuid4())
                    conn.execute(
                        "INSERT INTO transitions "
                        "(id, from_screen_id, to_screen_id, element_id, action_type) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (
                            transition_id,
                            transition["from_screen_id"],
                            transition["to_screen_id"],
                            transition.get("element_id"),
                            str(transition.get("action_type", "observed")),
                        ),
                    )
                conn.commit()
            except Exception:
                conn.rollback()
                raise

        return {
            "dry_run": False,
            "screen_id": screen_id,
            "screen_created": screen_created,
            "elements_added": elements_added,
            "transition_id": transition_id,
        }

    def get_screen(self, screen_id: str) -> Optional[Dict[str, Any]]:
        with self._db() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM screens WHERE id = ?", (screen_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_screen_by_fingerprint(self, fingerprint: str) -> Optional[Dict[str, Any]]:
        with self._db() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM screens WHERE fingerprint = ?", (fingerprint,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_element(self, element_id: str) -> Optional[Dict[str, Any]]:
        with self._db() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM elements WHERE id = ?", (element_id,))
            row = cursor.fetchone()
            return dict(row) if row else None


    def get_elements_for_screen(self, screen_id: str) -> List[Dict[str, Any]]:
        with self._db() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM elements WHERE screen_id = ?", (screen_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_transitions(self, from_screen_id: Optional[str] = None, to_screen_id: Optional[str] = None) -> List[Dict[str, Any]]:
        query = "SELECT * FROM transitions WHERE 1=1"
        params = []
        if from_screen_id:
            query += " AND from_screen_id = ?"
            params.append(from_screen_id)
        if to_screen_id:
            query += " AND to_screen_id = ?"
            params.append(to_screen_id)
        
        with self._db() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def save_checkpoint(self, checkpoint_path: str, screen_id: str, element_id: Optional[str] = None, manifest: Optional[dict[str, Any]] = None) -> None:
        """Saves current progress to a checkpoint file."""
        data = {
            "screen_id": screen_id,
            "element_id": element_id,
            "manifest": manifest,
            "timestamp": datetime.now().isoformat()
        }
        with open(checkpoint_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def load_checkpoint(self, checkpoint_path: str) -> Optional[Dict[str, Any]]:
        """Loads progress from a checkpoint file."""
        try:
            with open(checkpoint_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return None

