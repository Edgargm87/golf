"""Tests para backend/engine/altas_bajas.py"""
import pytest
from backend.engine.altas_bajas import (
    count_bajas,
    count_altas,
    calc_baja_differential,
    calc_pair_settlement,
    calc_field_settlements,
    build_player_hole_summary,
)


def make_holes(net_scores: list[int], par: int = 4) -> list[dict]:
    """Helper: crea lista de hoyos con scores netos vs un mismo par."""
    return [{"net_score": s, "par": par} for s in net_scores]


class TestCountBajas:
    def test_all_bajas(self):
        holes = make_holes([3, 4, 3])  # par=4: todos ≤ 4
        assert count_bajas(holes) == 3

    def test_no_bajas(self):
        holes = make_holes([5, 6, 7])  # par=4: todos > 4
        assert count_bajas(holes) == 0

    def test_mixed(self):
        holes = make_holes([3, 5, 4, 6, 4])
        # Bajas: 3 ≤4, 4 ≤4, 4 ≤4 → 3
        assert count_bajas(holes) == 3

    def test_empty(self):
        assert count_bajas([]) == 0

    def test_par_score_is_baja(self):
        """El par exacto cuenta como baja."""
        holes = make_holes([4], par=4)
        assert count_bajas(holes) == 1

    def test_different_pars(self):
        holes = [
            {"net_score": 3, "par": 3},  # par → baja
            {"net_score": 4, "par": 3},  # bogey → alta
            {"net_score": 4, "par": 5},  # birdie → baja
        ]
        assert count_bajas(holes) == 2


class TestCountAltas:
    def test_all_altas(self):
        holes = make_holes([5, 6, 7])
        assert count_altas(holes) == 3

    def test_no_altas(self):
        holes = make_holes([3, 4, 2])
        assert count_altas(holes) == 0

    def test_par_not_alta(self):
        """El par exacto NO es alta."""
        holes = make_holes([4], par=4)
        assert count_altas(holes) == 0


class TestCalcBajaDifferential:
    def test_equal_bajas(self):
        assert calc_baja_differential(9, 9) == 0

    def test_a_wins(self):
        assert calc_baja_differential(12, 8) == 4

    def test_b_wins(self):
        assert calc_baja_differential(5, 10) == -5

    def test_one_vs_zero(self):
        assert calc_baja_differential(1, 0) == 1


class TestCalcPairSettlement:
    def test_a_wins(self):
        # A tiene 12 bajas, B tiene 9 → diff=3, bet=5000
        result = calc_pair_settlement(12, 9, 5_000)
        assert result == 15_000.0

    def test_b_wins(self):
        # A tiene 7 bajas, B tiene 11 → diff=-4, bet=5000
        result = calc_pair_settlement(7, 11, 5_000)
        assert result == -20_000.0

    def test_tie(self):
        result = calc_pair_settlement(9, 9, 10_000)
        assert result == 0.0

    def test_zero_bet(self):
        result = calc_pair_settlement(15, 3, 0)
        assert result == 0.0


class TestCalcFieldSettlements:
    def test_zero_sum(self):
        """La suma de todos los settlements debe ser 0."""
        player_bajas = {1: 10, 2: 8, 3: 12, 4: 6}
        results = calc_field_settlements(player_bajas, bet_per_baja=5_000)
        assert abs(sum(results.values())) < 0.01

    def test_leader_collects(self):
        """El jugador con más bajas cobra neto positivo."""
        player_bajas = {1: 14, 2: 8, 3: 9}
        results = calc_field_settlements(player_bajas, bet_per_baja=5_000)
        assert results[1] > 0
        assert results[2] < 0
        assert results[3] < 0

    def test_equal_bajas_all_zero(self):
        """Si todos tienen las mismas bajas, nadie cobra ni paga."""
        player_bajas = {1: 9, 2: 9, 3: 9}
        results = calc_field_settlements(player_bajas, bet_per_baja=10_000)
        assert all(v == 0.0 for v in results.values())

    def test_single_player(self):
        """Un solo jugador → sin liquidación."""
        results = calc_field_settlements({1: 10}, bet_per_baja=5_000)
        assert results == {1: 0.0}


class TestBuildPlayerHoleSummary:
    def test_basic(self):
        scores = [
            {"player_id": 1, "hole": 1, "net_score": 3},
            {"player_id": 1, "hole": 2, "net_score": 5},
            {"player_id": 2, "hole": 1, "net_score": 4},
        ]
        pars = {1: 4, 2: 4}
        summary = build_player_hole_summary(scores, pars)

        assert summary[1]["bajas"] == 1   # hoyo 1: 3 ≤ 4; hoyo 2: 5 > 4
        assert summary[1]["altas"] == 1
        assert summary[1]["holes_played"] == 2

        assert summary[2]["bajas"] == 1   # hoyo 1: 4 ≤ 4
        assert summary[2]["altas"] == 0

    def test_default_par_4(self):
        """Si el hoyo no está en pars, usa par 4 por defecto."""
        scores = [{"player_id": 1, "hole": 99, "net_score": 4}]
        summary = build_player_hole_summary(scores, pars={})
        assert summary[1]["bajas"] == 1
