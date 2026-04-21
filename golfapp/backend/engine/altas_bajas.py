"""
Motor Altas & Bajas — cálculos puros sin I/O.

Reglas del juego:
  · Cada hoyo es "baja" si el score neto ≤ par, "alta" si neto > par.
  · Se cuenta el número de bajas de cada jugador en los 18 hoyos.
  · Al final de la jornada se liquida con base en el diferencial de bajas
    entre cada par de jugadores: quien tiene más bajas cobra.
  · La apuesta base (bet_per_baja) multiplica el diferencial.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class HoleResult:
    hole: int
    net_score: int
    par: int
    is_baja: bool  # neto ≤ par


def classify_hole(net_score: int, par: int) -> HoleResult:
    """Determina si un hoyo es 'baja' (neto ≤ par)."""
    return HoleResult(
        hole=0,          # caller sets hole number
        net_score=net_score,
        par=par,
        is_baja=(net_score <= par),
    )


def count_bajas(hole_results: list[dict]) -> int:
    """
    Cuenta hoyos 'baja' para un jugador.

    Args:
        hole_results: lista de dicts con claves 'net_score' y 'par'

    Returns:
        Número de hoyos donde net_score ≤ par
    """
    return sum(1 for h in hole_results if h["net_score"] <= h["par"])


def count_altas(hole_results: list[dict]) -> int:
    """Cuenta hoyos 'alta' para un jugador (neto > par)."""
    return sum(1 for h in hole_results if h["net_score"] > h["par"])


def calc_baja_differential(bajas_a: int, bajas_b: int) -> int:
    """
    Diferencial de bajas entre dos jugadores.
    Positivo → jugador A gana, negativo → jugador B gana.
    """
    return bajas_a - bajas_b


def calc_pair_settlement(bajas_a: int, bajas_b: int, bet_per_baja: float) -> float:
    """
    Liquidación entre dos jugadores dado su conteo de bajas.

    Returns:
        Monto neto para jugador A (positivo = cobra, negativo = paga).
        El jugador B recibe el valor opuesto.
    """
    diff = calc_baja_differential(bajas_a, bajas_b)
    return diff * bet_per_baja


def calc_field_settlements(
    player_bajas: dict[int, int],
    bet_per_baja: float,
) -> dict[int, float]:
    """
    Liquida todos contra todos en el campo.

    Args:
        player_bajas: {player_id: baja_count}
        bet_per_baja: apuesta en COP por diferencial de baja

    Returns:
        {player_id: net_amount}  (positivo = cobra, negativo = paga)
    """
    players = list(player_bajas.keys())
    results: dict[int, float] = {p: 0.0 for p in players}

    for i in range(len(players)):
        for j in range(i + 1, len(players)):
            a, b = players[i], players[j]
            amount = calc_pair_settlement(player_bajas[a], player_bajas[b], bet_per_baja)
            results[a] += amount
            results[b] -= amount

    return results


def build_player_hole_summary(
    scores: list[dict],
    pars: dict[int, int],
) -> dict[int, dict]:
    """
    Construye resumen por jugador: {player_id: {bajas, altas, holes_played}}.

    Args:
        scores: lista de dicts con {player_id, hole, net_score}
        pars:   {hole_number: par}
    """
    summary: dict[int, dict] = {}
    for s in scores:
        pid = s["player_id"]
        if pid not in summary:
            summary[pid] = {"bajas": 0, "altas": 0, "holes_played": 0}
        par = pars.get(s["hole"], 4)
        if s["net_score"] <= par:
            summary[pid]["bajas"] += 1
        else:
            summary[pid]["altas"] += 1
        summary[pid]["holes_played"] += 1
    return summary
