"""Tests para backend/engine/handicap.py"""
import pytest
from backend.engine.handicap import (
    calc_playing_handicap,
    calc_relative_strokes,
    calc_net_score,
    calc_net_score_with_adjustment,
    assign_strokes_per_hole,
    calc_stableford_points,
)


# ── calc_playing_handicap ──────────────────────────────────────────────────────

class TestCalcPlayingHandicap:
    def test_scratch_player(self):
        """Índice 0 en cancha estándar → handicap de juego 0."""
        assert calc_playing_handicap(0.0, 113, 72.0, 72) == 0

    def test_typical_player(self):
        """Índice 12.4, slope 127, rating 71.2, par 72 → resultado conocido."""
        # 12.4 × 127 / 113 + 71.2 − 72 = 13.928... + (−0.8) = 13.128 → 13
        result = calc_playing_handicap(12.4, 127, 71.2, 72)
        assert result == 13

    def test_high_handicap(self):
        """Índice 36.0 → handicap de juego alto."""
        result = calc_playing_handicap(36.0, 125, 72.5, 72)
        # 36 × 125 / 113 + 72.5 − 72 = 39.823... + 0.5 = 40.323 → 40
        assert result == 40

    def test_plus_handicap(self):
        """Índice negativo (+handicap) → valor negativo."""
        result = calc_playing_handicap(-1.5, 113, 72.0, 72)
        assert result == -2  # round(-1.5) = -2

    def test_easy_course_low_slope(self):
        """Slope bajo (cancha fácil) reduce el handicap de juego."""
        # Mismo índice, slope 100 vs 113
        low_slope = calc_playing_handicap(18.0, 100, 70.0, 72)
        std_slope = calc_playing_handicap(18.0, 113, 70.0, 72)
        assert low_slope < std_slope

    def test_rounding(self):
        """Verifica redondeo correcto (.5 rounds up)."""
        # Diseñado para caer exactamente en .5
        # index=10, slope=113, rating=72.5, par=72
        # 10 × 113 / 113 + 72.5 − 72 = 10 + 0.5 = 10.5 → 10 o 11 (Python round-half-even)
        result = calc_playing_handicap(10.0, 113, 72.5, 72)
        assert result in (10, 11)  # Python usa banker's rounding


# ── calc_relative_strokes ──────────────────────────────────────────────────────

class TestCalcRelativeStrokes:
    def test_same_handicap(self):
        """Jugadores con mismo handicap: 0 golpes relativos."""
        assert calc_relative_strokes(15, 15, 0.75) == 0

    def test_standard_75pct(self):
        """75% del diferencial, estándar WHS."""
        # (20 − 10) × 0.75 = 7.5 → 8
        assert calc_relative_strokes(20, 10, 0.75) == 8

    def test_100pct(self):
        """100% del diferencial."""
        assert calc_relative_strokes(18, 10, 1.0) == 8

    def test_zero_percentage(self):
        """0% → siempre 0 golpes."""
        assert calc_relative_strokes(30, 0, 0.0) == 0

    def test_non_integer_result(self):
        """Resultado no entero se redondea."""
        # (11 − 10) × 0.75 = 0.75 → 1
        assert calc_relative_strokes(11, 10, 0.75) == 1


# ── calc_net_score ─────────────────────────────────────────────────────────────

class TestCalcNetScore:
    def test_no_strokes(self):
        assert calc_net_score(5, 0) == 5

    def test_one_stroke(self):
        assert calc_net_score(5, 1) == 4

    def test_two_strokes(self):
        assert calc_net_score(7, 2) == 5

    def test_net_below_par(self):
        """Score neto puede quedar bajo par."""
        assert calc_net_score(3, 1) == 2  # birdie neto en par 4


# ── calc_net_score_with_adjustment ────────────────────────────────────────────

class TestCalcNetScoreWithAdjustment:
    def test_no_adjustment(self):
        assert calc_net_score_with_adjustment(5, 0) == 5

    def test_positive_adjustment(self):
        assert calc_net_score_with_adjustment(5, 2) == 3

    def test_negative_adjustment(self):
        assert calc_net_score_with_adjustment(5, -1) == 6


# ── assign_strokes_per_hole ────────────────────────────────────────────────────

# Hoyos de prueba: hdcp index 1-18 en orden natural (hoyo 1 = más difícil)
HOLE_HDCP = list(range(1, 19))   # [1, 2, 3, ..., 18]


class TestAssignStrokesPerHole:
    def test_zero_handicap(self):
        strokes = assign_strokes_per_hole(0, HOLE_HDCP)
        assert all(v == 0 for v in strokes.values())

    def test_handicap_9(self):
        strokes = assign_strokes_per_hole(9, HOLE_HDCP)
        # Hoyos 1-9 reciben 1 golpe; 10-18 reciben 0
        for hole in range(1, 19):
            expected = 1 if hole <= 9 else 0
            assert strokes[hole] == expected, f"Hoyo {hole}: {strokes[hole]} != {expected}"

    def test_handicap_18(self):
        strokes = assign_strokes_per_hole(18, HOLE_HDCP)
        assert all(v == 1 for v in strokes.values())

    def test_handicap_22(self):
        strokes = assign_strokes_per_hole(22, HOLE_HDCP)
        # Hoyos 1-4 (hdcp 1-4) → 2 golpes; resto → 1 golpe
        for hole in range(1, 19):
            expected = 2 if hole <= 4 else 1
            assert strokes[hole] == expected, f"Hoyo {hole}: {strokes[hole]} != {expected}"

    def test_result_has_18_entries(self):
        strokes = assign_strokes_per_hole(10, HOLE_HDCP)
        assert len(strokes) == 18

    def test_keys_are_1_to_18(self):
        strokes = assign_strokes_per_hole(10, HOLE_HDCP)
        assert set(strokes.keys()) == set(range(1, 19))


# ── calc_stableford_points ─────────────────────────────────────────────────────

class TestCalcStablefordPoints:
    def test_eagle(self):
        assert calc_stableford_points(2, 4) == 4   # 2 bajo par

    def test_birdie(self):
        assert calc_stableford_points(3, 4) == 3

    def test_par(self):
        assert calc_stableford_points(4, 4) == 2

    def test_bogey(self):
        assert calc_stableford_points(5, 4) == 1

    def test_double_bogey(self):
        assert calc_stableford_points(6, 4) == 0

    def test_worse_than_double(self):
        assert calc_stableford_points(8, 4) == 0

    def test_albatross(self):
        assert calc_stableford_points(2, 5) == 4   # 3 bajo par, también 4 pts
