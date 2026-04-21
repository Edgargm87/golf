"""
Motor Copenhague (Best-Ball por equipos) — cálculos puros sin I/O.

Reglas del juego:
  · Se forman parejas (equipo A vs equipo B).
  · En cada hoyo, el equipo usa el MEJOR score neto entre sus dos jugadores.
  · Se comparan los mejores scores de ambos equipos hoyo a hoyo (match play).
  · El equipo que gane más hoyos cobra al perdedor: bet_per_hole × diferencial.
  · Puede haber múltiples enfrentamientos de parejas en el mismo round.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TeamHoleResult:
    hole: int
    team_a_best: int      # mejor score neto del equipo A
    team_b_best: int      # mejor score neto del equipo B
    winner: str | None    # 'A', 'B', o None (empate)


def best_ball(scores: list[int]) -> int:
    """Retorna el mejor (menor) score neto de una lista."""
    if not scores:
        raise ValueError("Se requiere al menos un score")
    return min(scores)


def compare_hole(team_a_best: int, team_b_best: int, hole: int) -> TeamHoleResult:
    """
    Compara los mejores scores netos de dos equipos en un hoyo.

    Returns:
        TeamHoleResult con el ganador del hoyo ('A', 'B' o None).
    """
    if team_a_best < team_b_best:
        winner = "A"
    elif team_b_best < team_a_best:
        winner = "B"
    else:
        winner = None

    return TeamHoleResult(
        hole=hole,
        team_a_best=team_a_best,
        team_b_best=team_b_best,
        winner=winner,
    )


def calc_match_scores(hole_results: list[TeamHoleResult]) -> dict[str, int]:
    """
    Acumula puntos de match play para los 18 hoyos.

    Returns:
        {'A': holes_won, 'B': holes_won, 'ties': tied_holes}
    """
    score = {"A": 0, "B": 0, "ties": 0}
    for r in hole_results:
        if r.winner == "A":
            score["A"] += 1
        elif r.winner == "B":
            score["B"] += 1
        else:
            score["ties"] += 1
    return score


def calc_copenhague_settlement(
    holes_won_a: int,
    holes_won_b: int,
    bet_per_hole: float,
) -> float:
    """
    Liquida el partido entre dos equipos.

    Returns:
        Monto neto para equipo A (positivo = cobra, negativo = paga).
        Equipo B recibe el opuesto.
    """
    diff = holes_won_a - holes_won_b
    return diff * bet_per_hole


def build_team_leaderboard(
    scores: list[dict],
    teams: dict[int, str],    # {player_id: 'A' | 'B'}
    total_holes: int = 18,
) -> list[TeamHoleResult]:
    """
    Construye el resultado hoyo a hoyo para un enfrentamiento de equipos.

    Args:
        scores:      [{player_id, hole, net_score}]
        teams:       {player_id: 'A' | 'B'}
        total_holes: número de hoyos

    Returns:
        Lista de TeamHoleResult (sólo hoyos con scores de ambos equipos).
    """
    # Agrupar por hoyo y equipo
    by_hole: dict[int, dict[str, list[int]]] = {
        h: {"A": [], "B": []} for h in range(1, total_holes + 1)
    }

    for s in scores:
        team = teams.get(s["player_id"])
        if team and s["hole"] in by_hole:
            by_hole[s["hole"]][team].append(s["net_score"])

    results: list[TeamHoleResult] = []
    for hole in range(1, total_holes + 1):
        a_scores = by_hole[hole]["A"]
        b_scores = by_hole[hole]["B"]
        if a_scores and b_scores:
            results.append(compare_hole(best_ball(a_scores), best_ball(b_scores), hole))

    return results


def calc_multiple_matches(
    matches: list[dict],   # [{team_a_ids, team_b_ids}]
    scores: list[dict],    # [{player_id, hole, net_score}]
    bet_per_hole: float,
    total_holes: int = 18,
) -> list[dict]:
    """
    Procesa múltiples enfrentamientos y retorna liquidación por jugador.

    Args:
        matches: lista de partidos [{team_a_ids: [int], team_b_ids: [int]}]
        scores:  todos los scores del round

    Returns:
        [{match_index, team_a_ids, team_b_ids, holes_a, holes_b, settlement_a}]
    """
    results = []
    for i, match in enumerate(matches):
        teams = {}
        for pid in match["team_a_ids"]:
            teams[pid] = "A"
        for pid in match["team_b_ids"]:
            teams[pid] = "B"

        hole_results = build_team_leaderboard(scores, teams, total_holes)
        match_scores = calc_match_scores(hole_results)
        settlement_a = calc_copenhague_settlement(
            match_scores["A"], match_scores["B"], bet_per_hole
        )

        results.append({
            "match_index": i,
            "team_a_ids": match["team_a_ids"],
            "team_b_ids": match["team_b_ids"],
            "holes_won_a": match_scores["A"],
            "holes_won_b": match_scores["B"],
            "holes_tied": match_scores["ties"],
            "settlement_a": settlement_a,
            "settlement_b": -settlement_a,
        })

    return results
