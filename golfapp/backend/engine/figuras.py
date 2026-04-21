"""
Motor Figuras (Skins) — cálculos puros sin I/O.

Reglas del juego:
  · Cada hoyo tiene un valor base (bet_per_skin).
  · El jugador con el mejor score neto en el hoyo gana la figura.
  · Si hay empate, la figura se acumula al siguiente hoyo (carryover).
  · Las figuras no ganadas al final del round se reparten entre todos.
  · Variante Stableford: los puntos (eagle=4, birdie=3, etc.) determinan
    el ganador de cada hoyo; el carryover funciona igual.
"""

from dataclasses import dataclass, field


@dataclass
class SkinResult:
    hole: int
    winner_id: int | None      # None = empate / carryover
    value: int                 # número de skins acumuladas en este hoyo
    tied_player_ids: list[int] = field(default_factory=list)


def calc_skin_per_hole(
    hole: int,
    hole_scores: list[dict],   # [{player_id, net_score}]
    carryover: int,
) -> tuple[SkinResult, int]:
    """
    Determina el ganador de una figura (o empate).

    Args:
        hole:        número de hoyo (1-18)
        hole_scores: scores de todos los jugadores en este hoyo
        carryover:   figuras acumuladas de hoyos anteriores

    Returns:
        (SkinResult, nuevo_carryover)
    """
    if not hole_scores:
        return SkinResult(hole=hole, winner_id=None, value=0), carryover

    min_score = min(s["net_score"] for s in hole_scores)
    winners = [s for s in hole_scores if s["net_score"] == min_score]
    skin_value = 1 + carryover

    if len(winners) == 1:
        return (
            SkinResult(hole=hole, winner_id=winners[0]["player_id"], value=skin_value),
            0,
        )
    else:
        tied_ids = [s["player_id"] for s in winners]
        return (
            SkinResult(hole=hole, winner_id=None, value=0, tied_player_ids=tied_ids),
            skin_value,
        )


def calc_all_skins(
    scores: list[dict],        # [{player_id, hole, net_score}]
    total_holes: int = 18,
) -> list[SkinResult]:
    """
    Calcula todas las figuras de un round.

    Args:
        scores:      lista de scores completos del round
        total_holes: número de hoyos (default 18)

    Returns:
        Lista de SkinResult por hoyo.
        El carryover final (no ganado) queda en value=0, winner_id=None.
    """
    # Agrupar por hoyo
    by_hole: dict[int, list[dict]] = {h: [] for h in range(1, total_holes + 1)}
    for s in scores:
        if s["hole"] in by_hole:
            by_hole[s["hole"]].append(s)

    results: list[SkinResult] = []
    carryover = 0

    for hole in range(1, total_holes + 1):
        result, carryover = calc_skin_per_hole(hole, by_hole[hole], carryover)
        results.append(result)

    # Si quedan carryovers al final, nadie los gana (se devuelven)
    if carryover > 0:
        results.append(SkinResult(hole=0, winner_id=None, value=carryover))

    return results


def calc_skins_settlement(
    skin_results: list[SkinResult],
    num_players: int,
    bet_per_skin: float,
) -> dict[int, float]:
    """
    Liquida el juego de figuras.

    Cada figura ganada vale: bet_per_skin × num_players
    Cada jugador pone: bet_per_skin × total_skins_en_juego

    Returns:
        {player_id: net_amount}  (positivo = cobra, negativo = paga)
    """
    # Solo cuentan las figuras efectivamente GANADAS (hoyos con winner_id).
    # Los hoyos empatados (value=0, winner_id=None) y el carryover final (hole=0)
    # no mueven dinero: las skins no reclamadas se devuelven.
    skins_won: dict[int, int] = {}
    total_skins_exchanged = 0  # suma de valores de skins efectivamente ganadas

    for r in skin_results:
        if r.hole == 0 or r.winner_id is None:
            continue
        skins_won[r.winner_id] = skins_won.get(r.winner_id, 0) + r.value
        total_skins_exchanged += r.value

    if total_skins_exchanged == 0:
        return {}

    value_per_skin = bet_per_skin * num_players
    contribution_per_player = bet_per_skin * total_skins_exchanged

    settlements: dict[int, float] = {}

    for player_id, won in skins_won.items():
        gross_winnings = won * value_per_skin
        settlements[player_id] = gross_winnings - contribution_per_player

    # Jugadores que aparecen en empates pero no ganaron ninguna figura
    all_player_ids: set[int] = set(skins_won.keys())
    for r in skin_results:
        all_player_ids.update(r.tied_player_ids)

    for pid in all_player_ids:
        if pid not in settlements:
            settlements[pid] = -contribution_per_player

    return settlements


def rank_by_skins(skin_results: list[SkinResult]) -> list[dict]:
    """
    Ranking de jugadores por número de figuras ganadas.

    Returns:
        Lista de {player_id, skins_won, total_value} ordenada desc.
    """
    tally: dict[int, dict] = {}
    for r in skin_results:
        if r.winner_id is not None:
            if r.winner_id not in tally:
                tally[r.winner_id] = {"player_id": r.winner_id, "skins_won": 0, "total_value": 0}
            tally[r.winner_id]["skins_won"] += 1
            tally[r.winner_id]["total_value"] += r.value

    return sorted(tally.values(), key=lambda x: (-x["skins_won"], -x["total_value"]))
