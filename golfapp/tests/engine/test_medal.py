"""Tests para backend/engine/medal.py"""
import pytest
from backend.engine.medal import (
    calc_gross_total,
    calc_net_total,
    calc_score_vs_par,
    rank_players,
    calc_medal_settlement,
    build_scorecard,
    get_medal_leaderboard,
)


class TestCalcGrossTotal:
    def test_standard_round(self):
        # Par scores del campo (par 72): 4+5+3+4+4+3+4+5+4 + 4+5+4+3+4+4+3+4+5 = 72
        scores = [4, 5, 3, 4, 4, 3, 4, 5, 4, 4, 5, 4, 3, 4, 4, 3, 4, 5]
        assert calc_gross_total(scores) == 72

    def test_perfect_round(self):
        # Par 72 sin errores
        scores = [4, 5, 3, 4, 4, 3, 4, 5, 4, 4, 5, 4, 3, 4, 4, 3, 4, 5]
        assert calc_gross_total(scores) == sum(scores)

    def test_empty(self):
        assert calc_gross_total([]) == 0

    def test_single_hole(self):
        assert calc_gross_total([5]) == 5


class TestCalcNetTotal:
    def test_handicap_subtracted(self):
        assert calc_net_total(80, 8) == 72

    def test_scratch_player(self):
        assert calc_net_total(72, 0) == 72

    def test_high_handicap(self):
        assert calc_net_total(100, 28) == 72


class TestCalcScoreVsPar:
    def test_under_par(self):
        assert calc_score_vs_par(70, 72) == -2

    def test_over_par(self):
        assert calc_score_vs_par(78, 72) == 6

    def test_even_par(self):
        assert calc_score_vs_par(72, 72) == 0


class TestRankPlayers:
    def test_sorted_by_net(self):
        players = [
            {"player_id": 1, "net_total": 75, "gross_total": 85},
            {"player_id": 2, "net_total": 70, "gross_total": 82},
            {"player_id": 3, "net_total": 72, "gross_total": 79},
        ]
        ranked = rank_players(players)
        assert ranked[0]["player_id"] == 2
        assert ranked[1]["player_id"] == 3
        assert ranked[2]["player_id"] == 1

    def test_tiebreak_by_gross(self):
        players = [
            {"player_id": 1, "net_total": 72, "gross_total": 82},
            {"player_id": 2, "net_total": 72, "gross_total": 79},
        ]
        ranked = rank_players(players)
        assert ranked[0]["player_id"] == 2   # menor gross gana el desempate

    def test_single_player(self):
        players = [{"player_id": 1, "net_total": 80, "gross_total": 90}]
        ranked = rank_players(players)
        assert len(ranked) == 1


class TestCalcMedalSettlement:
    def test_winner_nets_positive(self):
        players = [
            {"player_id": 1, "net_total": 68, "gross_total": 80},
            {"player_id": 2, "net_total": 70, "gross_total": 82},
            {"player_id": 3, "net_total": 73, "gross_total": 78},
            {"player_id": 4, "net_total": 75, "gross_total": 90},
        ]
        ranked = rank_players(players)
        settlements = calc_medal_settlement(ranked, bet_amount=50_000)
        # Ganador neto (player 1) debe cobrar neto
        assert settlements[1]["net_settlement"] > 0

    def test_losers_pay(self):
        players = [
            {"player_id": 1, "net_total": 68, "gross_total": 80},
            {"player_id": 2, "net_total": 70, "gross_total": 82},
            {"player_id": 3, "net_total": 73, "gross_total": 78},
            {"player_id": 4, "net_total": 75, "gross_total": 90},
        ]
        ranked = rank_players(players)
        settlements = calc_medal_settlement(ranked, bet_amount=50_000)
        # Al menos uno debe pagar neto
        negatives = [v for v in settlements.values() if v["net_settlement"] < 0]
        assert len(negatives) > 0

    def test_zero_sum_approximate(self):
        """La suma de contributions − prizes debe ser ~0 (dinero interno al grupo)."""
        players = [
            {"player_id": i, "net_total": 70 + i, "gross_total": 80 + i}
            for i in range(1, 6)
        ]
        ranked = rank_players(players)
        settlements = calc_medal_settlement(ranked, bet_amount=20_000)
        total_prize = sum(
            v["net_prize"] + v["gross_prize"] for v in settlements.values()
        )
        total_contribution = sum(v["contribution"] for v in settlements.values())
        assert abs(total_prize - total_contribution) < 0.01

    def test_empty_field(self):
        assert calc_medal_settlement([], bet_amount=10_000) == {}


class TestGetMedalLeaderboard:
    PARS = {h: 4 for h in range(1, 19)}  # par 4 en todos los hoyos (par 72)
    PARS.update({3: 3, 6: 3, 12: 3, 16: 3, 2: 5, 9: 5, 11: 5, 18: 5})

    def _score_row(self, player_id: int, hole: int, gross: int, strokes: int = 0):
        net = gross - strokes
        return {
            "player_id": player_id,
            "hole": hole,
            "gross_score": gross,
            "net_score": net,
            "strokes_received": strokes,
            "playing_handicap": 8,
            "player_name": f"Jugador {player_id}",
        }

    def test_leader_first(self):
        scores = (
            [self._score_row(1, h, 4) for h in range(1, 10)] +   # 9 hoyos, gross 36
            [self._score_row(2, h, 5) for h in range(1, 10)]     # 9 hoyos, gross 45
        )
        leaderboard = get_medal_leaderboard(scores, self.PARS, course_par=72)
        assert leaderboard[0]["player_id"] == 1

    def test_partial_round_included(self):
        scores = [self._score_row(1, h, 4) for h in range(1, 5)]  # solo 4 hoyos
        leaderboard = get_medal_leaderboard(scores, self.PARS, course_par=72)
        assert len(leaderboard) == 1
        assert leaderboard[0]["holes_played"] == 4
