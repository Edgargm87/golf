"""
Rutas /api/rounds/{round_id}/settlements y /api/rounds/{round_id}/leaderboard
"""
import json
from fastapi import APIRouter, HTTPException

from backend.database import get_db, row_to_dict, rows_to_list
from backend.engine import (
    handicap as hc,
    medal as med,
    figuras as fig,
    altas_bajas as ab,
    copenhague as cop,
)

router = APIRouter(tags=["settlements"])


# ── Helpers internos ───────────────────────────────────────────────────────────

def _get_round_context(round_id: int, db):
    """Carga round, course, players y scores de un round."""
    round_row = row_to_dict(
        db.execute("SELECT * FROM rounds WHERE id=?", (round_id,)).fetchone()
    )
    if not round_row:
        raise HTTPException(404, "Round no encontrado")

    course = row_to_dict(
        db.execute("SELECT * FROM courses WHERE id=?", (round_row["course_id"],)).fetchone()
    )
    course["hole_handicaps"] = json.loads(course["hole_handicaps"])
    course["hole_pars"] = json.loads(course["hole_pars"])

    players = rows_to_list(db.execute(
        """SELECT p.id, p.name, p.handicap_index, rp.playing_handicap, rp.team
           FROM round_players rp
           JOIN players p ON p.id = rp.player_id
           WHERE rp.round_id = ?""",
        (round_id,),
    ).fetchall())

    scores = rows_to_list(db.execute(
        """SELECT s.player_id, s.hole, s.gross_score, s.net_score, s.strokes_received,
                  rp.playing_handicap, rp.team
           FROM scores s
           JOIN round_players rp ON rp.round_id=s.round_id AND rp.player_id=s.player_id
           WHERE s.round_id = ?
           ORDER BY s.player_id, s.hole""",
        (round_id,),
    ).fetchall())

    pars = {i + 1: p for i, p in enumerate(course["hole_pars"])}
    game_types = json.loads(round_row["game_types"])
    bet_config = json.loads(round_row["bet_config"])

    return round_row, course, players, scores, pars, game_types, bet_config


# ── Leaderboard en tiempo real ─────────────────────────────────────────────────

@router.get("/rounds/{round_id}/leaderboard")
def get_leaderboard(round_id: int):
    with get_db() as db:
        round_row, course, players, scores, pars, game_types, bet_config = \
            _get_round_context(round_id, db)

    player_map = {p["id"]: p for p in players}
    n_players = len(players)
    result = {
        "round_id": round_id,
        "status": round_row["status"],
        "game_types": game_types,
        "leaderboard": {},
    }

    # ── Medal ──────────────────────────────────────────────────────────────────
    if "medal" in game_types:
        scores_with_name = [
            {**s, "player_name": player_map.get(s["player_id"], {}).get("name", "?")}
            for s in scores
        ]
        board = med.get_medal_leaderboard(scores_with_name, pars, course["par"])
        result["leaderboard"]["medal"] = board

    # ── Skins / Figuras ────────────────────────────────────────────────────────
    if "skins" in game_types:
        skin_results = fig.calc_all_skins(scores)
        ranking = fig.rank_by_skins(skin_results)
        # Inyectar nombres
        for r in ranking:
            r["player_name"] = player_map.get(r["player_id"], {}).get("name", "?")
        # Detalle por hoyo
        hole_detail = []
        for sr in skin_results:
            if sr.hole == 0:
                continue
            hole_detail.append({
                "hole": sr.hole,
                "winner_id": sr.winner_id,
                "winner_name": player_map.get(sr.winner_id, {}).get("name") if sr.winner_id else None,
                "value": sr.value,
                "tied": [player_map.get(p, {}).get("name") for p in sr.tied_player_ids],
            })
        result["leaderboard"]["skins"] = {"ranking": ranking, "holes": hole_detail}

    # ── Altas & Bajas ──────────────────────────────────────────────────────────
    if "altas_bajas" in game_types:
        summary = ab.build_player_hole_summary(scores, pars)
        board_ab = []
        for pid, data in summary.items():
            board_ab.append({
                "player_id": pid,
                "player_name": player_map.get(pid, {}).get("name", "?"),
                "bajas": data["bajas"],
                "altas": data["altas"],
                "holes_played": data["holes_played"],
            })
        board_ab.sort(key=lambda x: -x["bajas"])
        result["leaderboard"]["altas_bajas"] = board_ab

    # ── Copenhague ─────────────────────────────────────────────────────────────
    if "copenhague" in game_types:
        # Construir equipos y enfrentamientos desde los jugadores
        teams_a = [p for p in players if p.get("team") == "A"]
        teams_b = [p for p in players if p.get("team") == "B"]
        team_map = {p["id"]: p["team"] for p in players if p.get("team")}

        if teams_a and teams_b:
            hole_results = cop.build_team_leaderboard(scores, team_map)
            match_scores = cop.calc_match_scores(hole_results)
            result["leaderboard"]["copenhague"] = {
                "team_a": [p["name"] for p in teams_a],
                "team_b": [p["name"] for p in teams_b],
                "holes_won_a": match_scores["A"],
                "holes_won_b": match_scores["B"],
                "holes_tied": match_scores["ties"],
                "holes_played": len(hole_results),
            }

    return result


# ── Calcular y guardar liquidación ─────────────────────────────────────────────

@router.post("/rounds/{round_id}/settlements/calculate", status_code=201)
def calculate_settlements(round_id: int):
    with get_db() as db:
        round_row, course, players, scores, pars, game_types, bet_config = \
            _get_round_context(round_id, db)

        player_map = {p["id"]: p for p in players}
        n_players = len(players)
        all_settlements: list[dict] = []

        # Borrar liquidaciones previas de este round
        db.execute("DELETE FROM settlements WHERE round_id=?", (round_id,))

        # ── Medal ──────────────────────────────────────────────────────────────
        if "medal" in game_types and bet_config.get("medal", 0) > 0:
            scores_with_name = [
                {**s, "player_name": player_map.get(s["player_id"], {}).get("name", "?")}
                for s in scores
            ]
            board = med.get_medal_leaderboard(scores_with_name, pars, course["par"])
            sett = med.calc_medal_settlement(board, bet_config["medal"])
            for pid, v in sett.items():
                db.execute(
                    "INSERT INTO settlements (round_id, player_id, game_type, amount, description) VALUES (?,?,?,?,?)",
                    (round_id, pid, "medal", v["net_settlement"],
                     f"Medal — #{v['rank_net']} neto · Bruto:{v['gross_prize']:,.0f}")
                )
                all_settlements.append({
                    "player_id": pid,
                    "player_name": player_map[pid]["name"],
                    "game_type": "medal",
                    "amount": v["net_settlement"],
                })

        # ── Skins ──────────────────────────────────────────────────────────────
        if "skins" in game_types and bet_config.get("skins", 0) > 0:
            skin_results = fig.calc_all_skins(scores)
            sett = fig.calc_skins_settlement(skin_results, n_players, bet_config["skins"])
            for pid, amount in sett.items():
                won = sum(1 for r in skin_results if r.winner_id == pid)
                db.execute(
                    "INSERT INTO settlements (round_id, player_id, game_type, amount, description) VALUES (?,?,?,?,?)",
                    (round_id, pid, "skins", amount, f"Figuras — {won} figura(s) ganada(s)")
                )
                all_settlements.append({
                    "player_id": pid,
                    "player_name": player_map.get(pid, {}).get("name", "?"),
                    "game_type": "skins",
                    "amount": amount,
                })

        # ── Altas & Bajas ──────────────────────────────────────────────────────
        if "altas_bajas" in game_types and bet_config.get("altas_bajas", 0) > 0:
            summary = ab.build_player_hole_summary(scores, pars)
            player_bajas = {pid: data["bajas"] for pid, data in summary.items()}
            sett = ab.calc_field_settlements(player_bajas, bet_config["altas_bajas"])
            for pid, amount in sett.items():
                bajas = player_bajas.get(pid, 0)
                db.execute(
                    "INSERT INTO settlements (round_id, player_id, game_type, amount, description) VALUES (?,?,?,?,?)",
                    (round_id, pid, "altas_bajas", amount, f"Altas & Bajas — {bajas} bajas")
                )
                all_settlements.append({
                    "player_id": pid,
                    "player_name": player_map.get(pid, {}).get("name", "?"),
                    "game_type": "altas_bajas",
                    "amount": amount,
                })

        # ── Copenhague ─────────────────────────────────────────────────────────
        if "copenhague" in game_types and bet_config.get("copenhague", 0) > 0:
            team_map = {p["id"]: p.get("team") for p in players if p.get("team")}
            teams_a_ids = [pid for pid, t in team_map.items() if t == "A"]
            teams_b_ids = [pid for pid, t in team_map.items() if t == "B"]

            if teams_a_ids and teams_b_ids:
                hole_results = cop.build_team_leaderboard(scores, team_map)
                match_scores = cop.calc_match_scores(hole_results)
                settlement_a = cop.calc_copenhague_settlement(
                    match_scores["A"], match_scores["B"], bet_config["copenhague"]
                )
                per_player_a = settlement_a / max(len(teams_a_ids), 1)
                per_player_b = -settlement_a / max(len(teams_b_ids), 1)

                for pid in teams_a_ids:
                    db.execute(
                        "INSERT INTO settlements (round_id, player_id, game_type, amount, description) VALUES (?,?,?,?,?)",
                        (round_id, pid, "copenhague", per_player_a,
                         f"Copenhague — Equipo A · {match_scores['A']}↓{match_scores['B']}")
                    )
                    all_settlements.append({
                        "player_id": pid,
                        "player_name": player_map.get(pid, {}).get("name", "?"),
                        "game_type": "copenhague",
                        "amount": per_player_a,
                    })

                for pid in teams_b_ids:
                    db.execute(
                        "INSERT INTO settlements (round_id, player_id, game_type, amount, description) VALUES (?,?,?,?,?)",
                        (round_id, pid, "copenhague", per_player_b,
                         f"Copenhague — Equipo B · {match_scores['B']}↓{match_scores['A']}")
                    )
                    all_settlements.append({
                        "player_id": pid,
                        "player_name": player_map.get(pid, {}).get("name", "?"),
                        "game_type": "copenhague",
                        "amount": per_player_b,
                    })

        # Marcar round como completado
        db.execute("UPDATE rounds SET status='completed' WHERE id=?", (round_id,))

    return {"round_id": round_id, "settlements": all_settlements}


@router.get("/rounds/{round_id}/settlements")
def get_settlements(round_id: int):
    with get_db() as db:
        if not db.execute("SELECT 1 FROM rounds WHERE id=?", (round_id,)).fetchone():
            raise HTTPException(404, "Round no encontrado")

        rows = rows_to_list(db.execute(
            """SELECT s.player_id, p.name as player_name,
                      s.game_type, s.amount, s.description
               FROM settlements s
               JOIN players p ON p.id = s.player_id
               WHERE s.round_id = ?
               ORDER BY s.game_type, s.amount DESC""",
            (round_id,),
        ).fetchall())

        # Resumen por jugador
        totals: dict[int, dict] = {}
        for r in rows:
            pid = r["player_id"]
            if pid not in totals:
                totals[pid] = {
                    "player_id": pid,
                    "player_name": r["player_name"],
                    "total": 0.0,
                    "by_game": {},
                }
            totals[pid]["total"] += r["amount"]
            totals[pid]["by_game"][r["game_type"]] = (
                totals[pid]["by_game"].get(r["game_type"], 0) + r["amount"]
            )

        summary = sorted(totals.values(), key=lambda x: -x["total"])
        return {"detail": rows, "summary": summary}
