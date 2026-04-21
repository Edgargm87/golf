"""Rutas /api/rounds"""
import json
from fastapi import APIRouter, HTTPException

from backend.database import get_db, row_to_dict, rows_to_list
from backend.engine.handicap import calc_playing_handicap, assign_strokes_per_hole
from backend.models import RoundCreate, RoundOut, RoundDetail

router = APIRouter(prefix="/rounds", tags=["rounds"])


def _enrich_round(row: dict, db) -> dict:
    """Agrega course_name y conteos a un round básico."""
    course = row_to_dict(
        db.execute("SELECT name FROM courses WHERE id=?", (row["course_id"],)).fetchone()
    )
    player_count = db.execute(
        "SELECT COUNT(*) FROM round_players WHERE round_id=?", (row["id"],)
    ).fetchone()[0]
    holes_completed = db.execute(
        """SELECT COALESCE(MIN(cnt), 0) FROM (
               SELECT COUNT(DISTINCT hole) as cnt FROM scores
               WHERE round_id=? GROUP BY player_id
           )""",
        (row["id"],),
    ).fetchone()[0]

    return {
        **row,
        "course_name": course["name"] if course else "Cancha desconocida",
        "game_types": json.loads(row["game_types"]),
        "bet_config": json.loads(row["bet_config"]),
        "player_count": player_count,
        "holes_completed": holes_completed,
    }


@router.get("", response_model=list[RoundOut])
def list_rounds(status: str | None = None):
    with get_db() as db:
        if status:
            rows = rows_to_list(
                db.execute("SELECT * FROM rounds WHERE status=? ORDER BY date DESC", (status,)).fetchall()
            )
        else:
            rows = rows_to_list(
                db.execute("SELECT * FROM rounds ORDER BY date DESC").fetchall()
            )
        return [_enrich_round(r, db) for r in rows]


@router.post("", status_code=201)
def create_round(body: RoundCreate):
    with get_db() as db:
        # Verificar cancha
        course = row_to_dict(
            db.execute("SELECT * FROM courses WHERE id=?", (body.course_id,)).fetchone()
        )
        if not course:
            raise HTTPException(404, "Cancha no encontrada")

        hole_handicaps = json.loads(course["hole_handicaps"])

        # Verificar jugadores
        placeholders = ",".join("?" * len(body.player_ids))
        players = rows_to_list(
            db.execute(
                f"SELECT id, handicap_index FROM players WHERE id IN ({placeholders}) AND active=1",
                body.player_ids,
            ).fetchall()
        )
        if len(players) != len(body.player_ids):
            raise HTTPException(400, "Uno o más jugadores no existen o están inactivos")

        # Validar asignaciones de equipo para Copenhague
        if "copenhague" in body.game_types:
            if not body.team_assignments:
                raise HTTPException(
                    400, "Se requieren asignaciones de equipo para el juego Copenhague"
                )
            assigned_ids = {t.player_id for t in body.team_assignments}
            if not all(pid in assigned_ids for pid in body.player_ids):
                raise HTTPException(
                    400, "Todos los jugadores deben tener equipo asignado para Copenhague"
                )

        # Verificar que ningún jugador esté en una ronda activa
        for pid in body.player_ids:
            active = db.execute(
                """SELECT r.id, c.name as course_name FROM round_players rp
                   JOIN rounds r ON r.id = rp.round_id
                   JOIN courses c ON c.id = r.course_id
                   WHERE rp.player_id = ? AND r.status = 'active'""",
                (pid,)
            ).fetchone()
            if active:
                player = row_to_dict(db.execute("SELECT name FROM players WHERE id=?", (pid,)).fetchone())
                raise HTTPException(
                    400,
                    f"El jugador '{player['name']}' ya está en una ronda activa (#{active['id']} - {active['course_name']}). Finaliza esa ronda primero."
                )

        # Crear round
        bet_config = body.bet_config.model_dump()
        cur = db.execute(
            "INSERT INTO rounds (date, course_id, game_types, bet_config, admin_pin) VALUES (?, ?, ?, ?, ?)",
            (
                body.date,
                body.course_id,
                json.dumps(body.game_types),
                json.dumps(bet_config),
                body.admin_pin,
            ),
        )
        round_id = cur.lastrowid

        # Agregar jugadores con handicaps calculados
        team_map = {}
        if body.team_assignments:
            team_map = {t.player_id: t.team for t in body.team_assignments}

        min_handicap = min(p["handicap_index"] for p in players)

        for p in players:
            playing_hdcp = calc_playing_handicap(
                p["handicap_index"],
                course["slope"],
                course["rating"],
                course["par"],
            )
            team = team_map.get(p["id"])
            db.execute(
                "INSERT INTO round_players (round_id, player_id, playing_handicap, team) VALUES (?, ?, ?, ?)",
                (round_id, p["id"], playing_hdcp, team),
            )

        row = row_to_dict(db.execute("SELECT * FROM rounds WHERE id=?", (round_id,)).fetchone())
        return _enrich_round(row, db)


@router.get("/player-check/{player_id}")
def check_player_active(player_id: int):
    """Check if player is in any active round."""
    with get_db() as db:
        row = db.execute(
            """SELECT r.id, c.name as course_name, r.date FROM round_players rp
               JOIN rounds r ON r.id = rp.round_id
               JOIN courses c ON c.id = r.course_id
               WHERE rp.player_id = ? AND r.status = 'active'""",
            (player_id,)
        ).fetchone()
        return {"has_active": row is not None, "active_round": row_to_dict(row)}


@router.get("/{round_id}")
def get_round(round_id: int):
    with get_db() as db:
        row = row_to_dict(
            db.execute("SELECT * FROM rounds WHERE id=?", (round_id,)).fetchone()
        )
        if not row:
            raise HTTPException(404, "Round no encontrado")

        enriched = _enrich_round(row, db)

        # Agregar detalle de jugadores
        players = rows_to_list(db.execute(
            """SELECT p.id, p.name, p.handicap_index, rp.playing_handicap, rp.team
               FROM round_players rp
               JOIN players p ON p.id = rp.player_id
               WHERE rp.round_id = ?
               ORDER BY p.name""",
            (round_id,),
        ).fetchall())

        # Agregar detalle de cancha
        course = row_to_dict(
            db.execute("SELECT * FROM courses WHERE id=?", (row["course_id"],)).fetchone()
        )
        if course:
            course["hole_handicaps"] = json.loads(course["hole_handicaps"])
            course["hole_pars"] = json.loads(course["hole_pars"])

        enriched["players"] = players
        enriched["course"] = course
        return enriched


@router.patch("/{round_id}/status")
def update_round_status(round_id: int, status: str):
    if status not in ("active", "completed"):
        raise HTTPException(400, "status debe ser 'active' o 'completed'")

    with get_db() as db:
        result = db.execute(
            "UPDATE rounds SET status=? WHERE id=?", (status, round_id)
        )
        if result.rowcount == 0:
            raise HTTPException(404, "Round no encontrado")
        return {"id": round_id, "status": status}


@router.get("/{round_id}/courses")
def get_round_course(round_id: int):
    """Retorna la cancha del round con hoyos y pares."""
    with get_db() as db:
        row = row_to_dict(
            db.execute(
                """SELECT c.* FROM rounds r
                   JOIN courses c ON c.id = r.course_id
                   WHERE r.id = ?""",
                (round_id,),
            ).fetchone()
        )
        if not row:
            raise HTTPException(404, "Round no encontrado")
        row["hole_handicaps"] = json.loads(row["hole_handicaps"])
        row["hole_pars"] = json.loads(row["hole_pars"])
        return row


@router.post("/{round_id}/verify-pin")
def verify_pin(round_id: int, body: dict):
    """Verifica el PIN de administrador de un round."""
    from backend.models import PinVerify
    pin = body.get("pin", "")
    with get_db() as db:
        row = row_to_dict(db.execute("SELECT admin_pin FROM rounds WHERE id=?", (round_id,)).fetchone())
        if not row:
            raise HTTPException(404, "Round no encontrado")
        if not row["admin_pin"]:
            return {"valid": True, "message": "Sin PIN configurado"}
        return {"valid": row["admin_pin"] == pin, "message": "OK" if row["admin_pin"] == pin else "PIN incorrecto"}


@router.get("/{round_id}/player-status/{player_id}")
def get_player_active_status(round_id: int, player_id: int):
    """Retorna si un jugador tiene rondas activas (excluyendo la actual)."""
    with get_db() as db:
        row = db.execute(
            """SELECT r.id, c.name as course_name, r.date FROM round_players rp
               JOIN rounds r ON r.id = rp.round_id
               JOIN courses c ON c.id = r.course_id
               WHERE rp.player_id = ? AND r.status = 'active' AND r.id != ?""",
            (player_id, round_id)
        ).fetchone()
        return {"has_active": row is not None, "active_round": row_to_dict(row)}

