"""Tests para backend/engine/copenhague.py"""
import pytest
from backend.engine.copenhague import (
    best_ball,
    compare_hole,
    calc_match_scores,
    calc_copenhague_settlement,
    build_team_leaderboard,
    calc_multiple_matches,
    TeamHoleResult,
)


class TestBestBall:
    def test_two_players(self):
        assert best_ball([4, 5]) == 4

    def test_single_player(self):
        assert best_ball([3]) == 3

    def test_three_players(self):
        assert best_ball([5, 3, 4]) == 3

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            best_ball([])

    def test_tie(self):
        assert best_ball([4, 4]) == 4


class TestCompareHole:
    def test_team_a_wins(self):
        result = compare_hole(3, 4, hole=1)
        assert result.winner == "A"
        assert result.hole == 1

    def test_team_b_wins(self):
        result = compare_hole(5, 4, hole=2)
        assert result.winner == "B"

    def test_tie(self):
        result = compare_hole(4, 4, hole=3)
        assert result.winner is None

    def test_scores_stored(self):
        result = compare_hole(3, 5, hole=7)
        assert result.team_a_best == 3
        assert result.team_b_best == 5


class TestCalcMatchScores:
    def test_all_a(self):
        holes = [TeamHoleResult(h, 3, 4, "A") for h in range(1, 19)]
        scores = calc_match_scores(holes)
        assert scores["A"] == 18
        assert scores["B"] == 0

    def test_all_tied(self):
        holes = [TeamHoleResult(h, 4, 4, None) for h in range(1, 19)]
        scores = calc_match_scores(holes)
        assert scores["ties"] == 18

    def test_mixed(self):
        holes = [
            TeamHoleResult(1, 3, 4, "A"),
            TeamHoleResult(2, 5, 4, "B"),
            TeamHoleResult(3, 4, 4, None),
        ]
        scores = calc_match_scores(holes)
        assert scores["A"] == 1
        assert scores["B"] == 1
        assert scores["ties"] == 1


class TestCalcCopenhagueSettlement:
    def test_a_wins_all(self):
        result = calc_copenhague_settlement(18, 0, bet_per_hole=10_000)
        assert result == 180_000.0

    def test_b_wins_all(self):
        result = calc_copenhague_settlement(0, 18, bet_per_hole=10_000)
        assert result == -180_000.0

    def test_equal_split(self):
        result = calc_copenhague_settlement(9, 9, bet_per_hole=5_000)
        assert result == 0.0

    def test_one_hole_difference(self):
        result = calc_copenhague_settlement(10, 9, bet_per_hole=20_000)
        assert result == 20_000.0


class TestBuildTeamLeaderboard:
    def _make_scores(self, data: list[tuple]) -> list[dict]:
        """data: [(player_id, hole, net_score)]"""
        return [{"player_id": p, "hole": h, "net_score": n} for p, h, n in data]

    def test_basic_matchup(self):
        scores = self._make_scores([
            (1, 1, 3), (2, 1, 4),   # Team A (1,2) vs Team B (3,4)
            (3, 1, 5), (4, 1, 6),
        ])
        teams = {1: "A", 2: "A", 3: "B", 4: "B"}
        results = build_team_leaderboard(scores, teams, total_holes=18)
        # Hole 1: A best=3, B best=5 → A wins
        assert len(results) == 1
        assert results[0].winner == "A"
        assert results[0].team_a_best == 3
        assert results[0].team_b_best == 5

    def test_missing_team_hole_excluded(self):
        """Si un equipo no tiene score en el hoyo, no se incluye ese hoyo."""
        scores = self._make_scores([
            (1, 1, 4),   # solo team A en hoyo 1
            (3, 2, 4),   # solo team B en hoyo 2
        ])
        teams = {1: "A", 3: "B"}
        results = build_team_leaderboard(scores, teams, total_holes=18)
        assert len(results) == 0   # Ningún hoyo completo


class TestCalcMultipleMatches:
    def test_two_matches(self):
        scores = [
            {"player_id": 1, "hole": 1, "net_score": 3},
            {"player_id": 2, "hole": 1, "net_score": 4},
            {"player_id": 3, "hole": 1, "net_score": 5},
            {"player_id": 4, "hole": 1, "net_score": 6},
        ]
        matches = [
            {"team_a_ids": [1], "team_b_ids": [2]},
            {"team_a_ids": [3], "team_b_ids": [4]},
        ]
        results = calc_multiple_matches(matches, scores, bet_per_hole=10_000, total_holes=18)
        assert len(results) == 2
        # Match 1: player1 (3) beats player2 (4)
        assert results[0]["holes_won_a"] == 1
        assert results[0]["settlement_a"] == 10_000.0
        # Match 2: player3 (5) beats player4 (6)
        assert results[1]["holes_won_a"] == 1
