"""Rutas /api/players"""
from fastapi import APIRouter, HTTPException

from backend.database import get_db, row_to_dict, rows_to_list
from backend.models import PlayerCreate, PlayerOut, PlayerUpdate

router = APIRouter(prefix="/players", tags=["players"])


@router.get("", response_model=list[PlayerOut])
def list_players(active_only: bool = True):
    with get_db() as db:
        if active_only:
            rows = db.execute(
                "SELECT id, name, handicap_index, active FROM players WHERE active=1 ORDER BY name"
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT id, name, handicap_index, active FROM players ORDER BY name"
            ).fetchall()
        return rows_to_list(rows)


@router.post("", response_model=PlayerOut, status_code=201)
def create_player(body: PlayerCreate):
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO players (name, handicap_index) VALUES (?, ?)",
            (body.name, body.handicap_index),
        )
        row = db.execute(
            "SELECT id, name, handicap_index, active FROM players WHERE id=?",
            (cur.lastrowid,),
        ).fetchone()
        return row_to_dict(row)


@router.get("/{player_id}", response_model=PlayerOut)
def get_player(player_id: int):
    with get_db() as db:
        row = db.execute(
            "SELECT id, name, handicap_index, active FROM players WHERE id=?",
            (player_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Jugador no encontrado")
        return row_to_dict(row)


@router.patch("/{player_id}", response_model=PlayerOut)
def update_player(player_id: int, body: PlayerUpdate):
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(400, "Sin campos para actualizar")

    set_clause = ", ".join(f"{k}=?" for k in updates)
    values = list(updates.values()) + [player_id]

    with get_db() as db:
        db.execute(f"UPDATE players SET {set_clause} WHERE id=?", values)
        row = db.execute(
            "SELECT id, name, handicap_index, active FROM players WHERE id=?",
            (player_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Jugador no encontrado")
        return row_to_dict(row)


@router.get("/{player_id}/history")
def player_history(player_id: int):
    """Historial de rounds y scores del jugador."""
    with get_db() as db:
        player = row_to_dict(
            db.execute("SELECT id, name, handicap_index FROM players WHERE id=?", (player_id,)).fetchone()
        )
        if not player:
            raise HTTPException(404, "Jugador no encontrado")

        rounds = rows_to_list(db.execute(
            """SELECT r.id, r.date, c.name as course_name, r.status,
                      rp.playing_handicap,
                      COUNT(s.id) as holes_played,
                      SUM(s.gross_score) as gross_total,
                      SUM(s.net_score) as net_total
               FROM round_players rp
               JOIN rounds r ON r.id = rp.round_id
               JOIN courses c ON c.id = r.course_id
               LEFT JOIN scores s ON s.round_id = r.id AND s.player_id = rp.player_id
               WHERE rp.player_id = ?
               GROUP BY r.id
               ORDER BY r.date DESC""",
            (player_id,),
        ).fetchall())

        return {"player": player, "rounds": rounds}
