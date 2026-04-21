"""Tests para backend/engine/figuras.py (Skins)"""
import pytest
from backend.engine.figuras import (
    calc_skin_per_hole,
    calc_all_skins,
    calc_skins_settlement,
    rank_by_skins,
    SkinResult,
)


class TestCalcSkinPerHole:
    def test_clear_winner(self):
        scores = [
            {"player_id": 1, "net_score": 3},
            {"player_id": 2, "net_score": 4},
            {"player_id": 3, "net_score": 5},
        ]
        result, new_carryover = calc_skin_per_hole(1, scores, carryover=0)
        assert result.winner_id == 1
        assert result.value == 1   # 1 skin + 0 carryover
        assert new_carryover == 0

    def test_tie_creates_carryover(self):
        scores = [
            {"player_id": 1, "net_score": 4},
            {"player_id": 2, "net_score": 4},
            {"player_id": 3, "net_score": 5},
        ]
        result, new_carryover = calc_skin_per_hole(1, scores, carryover=0)
        assert result.winner_id is None
        assert new_carryover == 1

    def test_carryover_adds_to_winner(self):
        scores = [
            {"player_id": 1, "net_score": 3},
            {"player_id": 2, "net_score": 5},
        ]
        result, new_carryover = calc_skin_per_hole(2, scores, carryover=2)
        assert result.winner_id == 1
        assert result.value == 3   # 1 + 2 carryover
        assert new_carryover == 0

    def test_empty_hole(self):
        result, new_carryover = calc_skin_per_hole(1, [], carryover=1)
        assert result.winner_id is None
        assert new_carryover == 1   # carryover se mantiene

    def test_all_tied(self):
        scores = [{"player_id": i, "net_score": 4} for i in range(1, 5)]
        result, carryover = calc_skin_per_hole(5, scores, carryover=0)
        assert result.winner_id is None
        assert carryover == 1
        assert set(result.tied_player_ids) == {1, 2, 3, 4}


class TestCalcAllSkins:
    def _make_scores(self, by_hole: dict[int, dict[int, int]]) -> list[dict]:
        """by_hole: {hole: {player_id: net_score}}"""
        scores = []
        for hole, players in by_hole.items():
            for pid, net in players.items():
                scores.append({"player_id": pid, "hole": hole, "net_score": net})
        return scores

    def test_one_winner_per_hole(self):
        scores = self._make_scores({
            1: {1: 3, 2: 4},
            2: {1: 5, 2: 4},
        })
        results = calc_all_skins(scores, total_holes=18)
        hole1 = next(r for r in results if r.hole == 1)
        hole2 = next(r for r in results if r.hole == 2)
        assert hole1.winner_id == 1
        assert hole2.winner_id == 2

    def test_carryover_chain(self):
        """Hoyo 1 empatado → hoyo 2 vale 2 skins."""
        scores = self._make_scores({
            1: {1: 4, 2: 4},   # empate → carryover
            2: {1: 3, 2: 5},   # jugador 1 gana 2 skins
        })
        results = calc_all_skins(scores, total_holes=18)
        hole2 = next(r for r in results if r.hole == 2)
        assert hole2.winner_id == 1
        assert hole2.value == 2

    def test_leftover_carryover_appended(self):
        """Si el round termina con carryover, se agrega un SkinResult hole=0."""
        # Todos los hoyos empatados → carryover permanente
        scores = [
            {"player_id": 1, "hole": 1, "net_score": 4},
            {"player_id": 2, "hole": 1, "net_score": 4},
        ]
        results = calc_all_skins(scores, total_holes=18)
        leftover = [r for r in results if r.hole == 0]
        assert len(leftover) == 1
        assert leftover[0].value == 1

    def test_empty_scores(self):
        results = calc_all_skins([], total_holes=18)
        # 18 hoyos sin ganador + 1 carryover (18 figuras acumuladas)
        winners = [r for r in results if r.winner_id is not None]
        assert len(winners) == 0


class TestCalcSkinsSettlement:
    def test_single_winner_all_skins(self):
        """Un jugador gana todas las figuras."""
        skin_results = [
            SkinResult(hole=i, winner_id=1, value=1) for i in range(1, 19)
        ]
        settlements = calc_skins_settlement(skin_results, num_players=4, bet_per_skin=10_000)
        assert settlements[1] > 0   # cobra
        for pid in [2, 3, 4]:
            if pid in settlements:
                assert settlements[pid] < 0

    def test_zero_sum_property(self):
        """La suma de liquidaciones debe ser ~0."""
        skin_results = [
            SkinResult(hole=1, winner_id=1, value=1),
            SkinResult(hole=2, winner_id=2, value=1),
            SkinResult(hole=3, winner_id=None, value=0),
        ]
        settlements = calc_skins_settlement(skin_results, num_players=2, bet_per_skin=5_000)
        total = sum(settlements.values())
        assert abs(total) < 0.01


class TestRankBySkins:
    def test_ranking_order(self):
        skin_results = [
            SkinResult(hole=1, winner_id=1, value=2),
            SkinResult(hole=2, winner_id=2, value=1),
            SkinResult(hole=3, winner_id=1, value=1),
        ]
        ranking = rank_by_skins(skin_results)
        assert ranking[0]["player_id"] == 1   # 2 skins ganadas
        assert ranking[1]["player_id"] == 2   # 1 skin

    def test_no_winners(self):
        results = rank_by_skins([SkinResult(hole=1, winner_id=None, value=0)])
        assert results == []
