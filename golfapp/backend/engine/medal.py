"""
Motor Medal (Stroke Play) — cálculos puros sin I/O.

Reglas del juego:
  · Se suman todos los scores brutos y netos de 18 hoyos.
  · El ganador neto es quien tiene el menor total neto.
  · El ganador bruto es quien tiene el menor total bruto.
  · Liquidación: fondo común repartido entre 1°, 2° y 3° neto + 1° bruto.
  · Estructura de pago estándar del grupo (configurable en bet_amount).
"""

from dataclasses import dataclass


@dataclass
class PlayerRound:
    player_id: int
    name: str
    gross_total: int
    net_total: int
    playing_handicap: int
    holes_played: int
    scores_by_hole: dict[int, dict]   # {hole: {gross, net, strokes, par}}


def calc_gross_total(hole_scores: list[int]) -> int:
    """Suma de scores brutos."""
    return sum(hole_scores)


def calc_net_total(gross_total: int, playing_handicap: int) -> int:
    """Net Total = Gross Total − Playing Handicap."""
    return gross_total - playing_handicap


def calc_score_vs_par(total: int, course_par: int) -> int:
    """Diferencial vs par del campo (negativo = bajo par)."""
    return total - course_par


def rank_players(
    players: list[dict],
    key: str = "net_total",
) -> list[dict]:
    """
    Ordena jugadores de menor a mayor score (stroke play: menos golpes = mejor).
    Desempate: primero por net, luego por gross.
    """
    return sorted(
        players,
        key=lambda p: (p[key], p.get("gross_total", 0)),
    )


def calc_medal_settlement(
    ranked_players: list[dict],
    bet_amount: float,
) -> dict[int, dict]:
    """
    Liquida el Medal Play con distribución estándar.

    Premio neto:
      1° neto → 50% del fondo neto
      2° neto → 30%
      3° neto → 20%

    Premio bruto:
      1° bruto → pot bruto separado

    El fondo se financia entre todos los jugadores.

    Args:
        ranked_players: lista con dicts que incluyen player_id, net_total, gross_total
        bet_amount:     apuesta base por jugador en COP

    Returns:
        {player_id: {net_prize, gross_prize, contribution, net_settlement}}
    """
    n = len(ranked_players)
    if n == 0:
        return {}

    net_pot = bet_amount * n * 0.80   # 80% del fondo → premios netos
    gross_pot = bet_amount * n * 0.20  # 20% del fondo → 1° bruto

    # Premios netos
    net_prizes = [0.0] * n
    if n >= 1:
        net_prizes[0] = net_pot * 0.50
    if n >= 2:
        net_prizes[1] = net_pot * 0.30
    if n >= 3:
        net_prizes[2] = net_pot * 0.20

    # Premios brutos
    gross_ranked = rank_players(ranked_players, key="gross_total")
    gross_winner_id = gross_ranked[0]["player_id"]

    settlements: dict[int, dict] = {}
    for i, p in enumerate(ranked_players):
        pid = p["player_id"]
        net_prize = net_prizes[i] if i < len(net_prizes) else 0.0
        gross_prize = gross_pot if pid == gross_winner_id else 0.0
        total_prize = net_prize + gross_prize
        net_settlement = total_prize - bet_amount

        settlements[pid] = {
            "rank_net": i + 1,
            "net_prize": net_prize,
            "gross_prize": gross_prize,
            "contribution": bet_amount,
            "net_settlement": net_settlement,
        }

    return settlements


def build_scorecard(
    scores: list[dict],     # [{player_id, hole, gross_score, net_score, strokes_received, par}]
    pars: dict[int, int],   # {hole: par}
) -> dict[int, PlayerRound]:
    """
    Construye el scorecard completo de cada jugador.

    Args:
        scores: scores completos del round
        pars:   par por hoyo

    Returns:
        {player_id: PlayerRound}
    """
    players: dict[int, dict] = {}

    for s in scores:
        pid = s["player_id"]
        if pid not in players:
            players[pid] = {
                "player_id": pid,
                "name": s.get("player_name", f"Jugador {pid}"),
                "playing_handicap": s.get("playing_handicap", 0),
                "holes": {},
            }
        players[pid]["holes"][s["hole"]] = {
            "gross": s["gross_score"],
            "net": s["net_score"],
            "strokes": s.get("strokes_received", 0),
            "par": pars.get(s["hole"], 4),
        }

    result: dict[int, PlayerRound] = {}
    for pid, data in players.items():
        holes = data["holes"]
        gross_total = sum(h["gross"] for h in holes.values())
        net_total = sum(h["net"] for h in holes.values())
        result[pid] = PlayerRound(
            player_id=pid,
            name=data["name"],
            gross_total=gross_total,
            net_total=net_total,
            playing_handicap=data["playing_handicap"],
            holes_played=len(holes),
            scores_by_hole=holes,
        )

    return result


def get_medal_leaderboard(
    scores: list[dict],
    pars: dict[int, int],
    course_par: int,
) -> list[dict]:
    """
    Retorna el leaderboard de Medal en tiempo real (round en progreso).

    Returns:
        Lista ordenada de {player_id, name, holes_played, gross_total,
                           net_total, vs_par_gross, vs_par_net, playing_handicap}
    """
    cards = build_scorecard(scores, pars)
    rows = []
    for card in cards.values():
        holes_played = card.holes_played
        expected_par = sum(pars.get(h, 4) for h in range(1, holes_played + 1)) if holes_played else 0
        rows.append({
            "player_id": card.player_id,
            "name": card.name,
            "holes_played": holes_played,
            "gross_total": card.gross_total,
            "net_total": card.net_total,
            "vs_par_gross": card.gross_total - expected_par,
            "vs_par_net": card.net_total - expected_par,
            "playing_handicap": card.playing_handicap,
        })

    return rank_players(rows, key="net_total")
