"""Rutas /api/rounds/{round_id}/scores"""
import json
from fastapi import APIRouter, HTTPException

from backend.database import get_db, row_to_dict, rows_to_list
from backend.engine.handicap import assign_strokes_per_hole
from backend.models import ScoreBatch, ScoreSubmit, ScoreOut

router = APIRouter(tags=["scores"])


def _calc_net(gross: int, hole: int, playing_handicap: int, hole_handicaps: list[int]) -> tuple[int, int]:
    """Retorna (net_score, strokes_received) para un hoyo."""
    strokes_map = assign_strokes_per_hole(playing_handicap, hole_handicaps)
    strokes = strokes_map.get(hole, 0)
    return gross - strokes, strokes


@router.get("/rounds/{round_id}/scores")
def get_scores(round_id: int):
    with get_db() as db:
        # Verificar round existe
        if not db.execute("SELECT 1 FROM rounds WHERE id=?", (round_id,)).fetchone():
            raise HTTPException(404, "Round no encontrado")

        rows = rows_to_list(db.execute(
            """SELECT s.player_id, p.name as player_name, s.hole,
                      s.gross_score, s.net_score, s.strokes_received
               FROM scores s
               JOIN players p ON p.id = s.player_id
               WHERE s.round_id = ?
               ORDER BY s.player_id, s.hole""",
            (round_id,),
        ).fetchall())
        return rows


@router.get("/rounds/{round_id}/scores/{player_id}")
def get_player_scores(round_id: int, player_id: int):
    with get_db() as db:
        rows = rows_to_list(db.execute(
            """SELECT s.hole, s.gross_score, s.net_score, s.strokes_received
               FROM scores s
               WHERE s.round_id=? AND s.player_id=?
               ORDER BY s.hole""",
            (round_id, player_id),
        ).fetchall())
        return rows


@router.post("/rounds/{round_id}/scores", status_code=201)
def submit_scores(round_id: int, body: ScoreBatch):
    with get_db() as db:
        # Obtener round y cancha
        round_row = row_to_dict(
            db.execute("SELECT * FROM rounds WHERE id=?", (round_id,)).fetchone()
        )
        if not round_row:
            raise HTTPException(404, "Round no encontrado")
        if round_row["status"] == "completed":
            raise HTTPException(400, "No se puede editar un round completado")

        course = row_to_dict(
            db.execute("SELECT * FROM courses WHERE id=?", (round_row["course_id"],)).fetchone()
        )
        hole_handicaps = json.loads(course["hole_handicaps"])

        saved = []
        for score in body.scores:
            # Verificar que el jugador pertenece al round
            rp = row_to_dict(
                db.execute(
                    "SELECT playing_handicap FROM round_players WHERE round_id=? AND player_id=?",
                    (round_id, score.player_id),
                ).fetchone()
            )
            if not rp:
                raise HTTPException(
                    400, f"Jugador {score.player_id} no participa en este round"
                )

            net, strokes = _calc_net(
                score.gross_score, score.hole, rp["playing_handicap"], hole_handicaps
            )

            db.execute(
                """INSERT INTO scores (round_id, player_id, hole, gross_score, net_score, strokes_received)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(round_id, player_id, hole) DO UPDATE SET
                       gross_score=excluded.gross_score,
                       net_score=excluded.net_score,
                       strokes_received=excluded.strokes_received""",
                (round_id, score.player_id, score.hole, score.gross_score, net, strokes),
            )
            saved.append({
                "player_id": score.player_id,
                "hole": score.hole,
                "gross_score": score.gross_score,
                "net_score": net,
                "strokes_received": strokes,
            })

        return {"saved": saved}


@router.delete("/rounds/{round_id}/scores/{player_id}/{hole}", status_code=204)
def delete_score(round_id: int, player_id: int, hole: int):
    with get_db() as db:
        result = db.execute(
            "DELETE FROM scores WHERE round_id=? AND player_id=? AND hole=?",
            (round_id, player_id, hole),
        )
        if result.rowcount == 0:
            raise HTTPException(404, "Score no encontrado")
