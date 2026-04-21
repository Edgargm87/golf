"""
Motor de handicap — cálculos puros sin I/O.
Basado en el sistema de handicap del Mundo Golf (USGA/WHS).
"""


def calc_playing_handicap(index: float, slope: int, rating: float, par: int) -> int:
    """Playing Handicap = ROUND(index × slope / 113 + rating − par, 0)"""
    return round(index * slope / 113 + rating - par)


def calc_relative_strokes(player_handicap: int, min_handicap: int, percentage: float) -> int:
    """ROUND(percentage × (player_handicap − min_handicap), 0)"""
    return round(percentage * (player_handicap - min_handicap))


def calc_net_score(gross: int, strokes: int) -> int:
    """Net = Gross − Strokes recibidos en el hoyo."""
    return gross - strokes


def calc_net_score_with_adjustment(net: int, adjustment: int) -> int:
    """Adjusted Net = Net − Adjustment (p.ej. ajuste de equipo)."""
    return net - adjustment


def assign_strokes_per_hole(playing_handicap: int, hole_handicaps: list[int]) -> dict[int, int]:
    """
    Asigna golpes de ventaja por hoyo según el handicap de juego.

    Args:
        playing_handicap: Handicap de juego calculado (puede ser negativo para scratch/+).
        hole_handicaps: Lista de 18 índices de dificultad (valores 1-18) para cada hoyo.
                        hole_handicaps[0] es el índice del hoyo 1, etc.

    Returns:
        dict {hole_number (1-18): strokes_received}

    Ejemplos:
        playing_handicap=10 → 1 golpe en los 10 hoyos más difíciles (hdcp 1-10)
        playing_handicap=22 → 2 golpes en hoyos hdcp 1-4, 1 golpe en hdcp 5-18
        playing_handicap=0  → 0 golpes en todos los hoyos
        playing_handicap=-2 → strokes negativos (scratch plus)
    """
    result: dict[int, int] = {}
    for i, hole_hdcp in enumerate(hole_handicaps):
        hole_num = i + 1
        strokes = 0
        if playing_handicap >= hole_hdcp:
            strokes = 1
        if playing_handicap >= 18 + hole_hdcp:
            strokes = 2
        if playing_handicap >= 36 + hole_hdcp:
            strokes = 3
        result[hole_num] = strokes
    return result


def calc_stableford_points(net_score: int, par: int) -> int:
    """
    Puntos Stableford netos.
      Eagle o mejor → 4 pts
      Birdie        → 3 pts
      Par           → 2 pts
      Bogey         → 1 pt
      Doble o peor  → 0 pts
    """
    diff = par - net_score
    if diff >= 2:
        return 4
    if diff == 1:
        return 3
    if diff == 0:
        return 2
    if diff == -1:
        return 1
    return 0
