import json
import sqlite3
from pathlib import Path
from typing import Optional

from app.engine.game_engine import create_new_game
from app.engine.state import GameState

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "app" / "storage" / "sessions.db"


def _get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row factory enabled."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize database tables for sessions and turn history."""
    with _get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                state_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS turn_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                turn_number INTEGER NOT NULL,
                player_command TEXT NOT NULL,
                actions_json TEXT NOT NULL,
                narration TEXT NOT NULL,
                state_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
            )
        """)
        conn.commit()


# Initialize tables on module import
init_db()


def create_session(session_id: str) -> GameState:
    """Create a new game state and persist it to SQLite."""
    state = create_new_game(session_id)
    save_session(state)
    return state


def get_session(session_id: str) -> Optional[GameState]:
    """Retrieve an existing game session from SQLite."""
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT state_json FROM sessions WHERE session_id = ?",
            (session_id,),
        )
        row = cursor.fetchone()
        if not row:
            return None

        data = json.loads(row["state_json"])
        return GameState.model_validate(data)


def save_session(state: GameState) -> None:
    """Save the latest game state to SQLite."""
    state_json = state.model_dump_json()
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sessions (session_id, state_json, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(session_id) DO UPDATE SET
                state_json = excluded.state_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (state.session_id, state_json),
        )
        conn.commit()


def delete_session(session_id: str) -> bool:
    """Delete a session and its turn history."""
    with _get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM sessions WHERE session_id = ?",
            (session_id,),
        )
        conn.execute(
            "DELETE FROM turn_history WHERE session_id = ?",
            (session_id,),
        )
        conn.commit()
        return cursor.rowcount > 0


def record_turn(
    session_id: str,
    turn_number: int,
    player_command: str,
    actions: list[dict],
    narration: str,
    state: GameState,
) -> None:
    """Record a turn in the replay history."""
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO turn_history
            (session_id, turn_number, player_command, actions_json, narration, state_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                turn_number,
                player_command,
                json.dumps(actions),
                narration,
                state.model_dump_json(),
            ),
        )
        conn.commit()


def get_replay(session_id: str) -> list[dict]:
    """Retrieve the full turn-by-turn history of a game session."""
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT turn_number, player_command, actions_json, narration, state_json, created_at
            FROM turn_history
            WHERE session_id = ?
            ORDER BY turn_number ASC, id ASC
            """,
            (session_id,),
        )
        rows = cursor.fetchall()

    history = []
    for r in rows:
        history.append({
            "turn_number": r["turn_number"],
            "command": r["player_command"],
            "actions": json.loads(r["actions_json"]),
            "narration": r["narration"],
            "state": json.loads(r["state_json"]),
            "timestamp": r["created_at"],
        })
    return history


def list_sessions(limit: int = 20) -> list[dict]:
    """List recent saved sessions."""
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT session_id, state_json, created_at, updated_at
            FROM sessions
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()

    result = []
    for r in rows:
        st = json.loads(r["state_json"])
        result.append({
            "session_id": r["session_id"],
            "room": st.get("current_room"),
            "health": st.get("health"),
            "coins": st.get("coins"),
            "turn_count": st.get("turn_count"),
            "game_won": st.get("game_won", False),
            "game_over": st.get("game_over", False),
            "updated_at": r["updated_at"],
        })
    return result
