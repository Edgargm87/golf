"""Modelos Pydantic para validación de requests/responses."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


# ── Players ────────────────────────────────────────────────────────────────────

class PlayerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    handicap_index: float = Field(ge=-10, le=54)


class PlayerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    handicap_index: Optional[float] = Field(default=None, ge=-10, le=54)
    active: Optional[bool] = None


class PlayerOut(BaseModel):
    id: int
    name: str
    handicap_index: float
    active: bool


# ── Courses ────────────────────────────────────────────────────────────────────

class CourseOut(BaseModel):
    id: int
    name: str
    rating: float
    slope: int
    par: int
    hole_handicaps: list[int]
    hole_pars: list[int]


# ── Rounds ─────────────────────────────────────────────────────────────────────

GameType = Literal["medal", "skins", "copenhague", "altas_bajas"]


class BetConfig(BaseModel):
    medal: float = Field(default=0, ge=0, description="Apuesta por jugador (COP)")
    skins: float = Field(default=0, ge=0, description="Valor de cada figura (COP)")
    copenhague: float = Field(default=0, ge=0, description="Apuesta por hoyo (COP)")
    altas_bajas: float = Field(default=0, ge=0, description="Apuesta por baja diferencial (COP)")


class TeamAssignment(BaseModel):
    player_id: int
    team: Literal["A", "B"]


class RoundCreate(BaseModel):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    course_id: int
    game_types: list[GameType] = Field(min_length=1)
    player_ids: list[int] = Field(min_length=2)
    bet_config: BetConfig = Field(default_factory=BetConfig)
    team_assignments: Optional[list[TeamAssignment]] = None
    admin_pin: str = Field(default='', max_length=20)

    @field_validator("game_types")
    @classmethod
    def no_duplicate_game_types(cls, v):
        if len(v) != len(set(v)):
            raise ValueError("game_types no puede tener duplicados")
        return v

    @field_validator("team_assignments")
    @classmethod
    def teams_required_for_copenhague(cls, v, info):
        # Se valida después en el router con más contexto
        return v


class RoundOut(BaseModel):
    id: int
    date: str
    course_id: int
    course_name: str
    game_types: list[str]
    status: str
    bet_config: dict
    player_count: int
    holes_completed: int


class RoundDetail(RoundOut):
    players: list[dict]
    course: dict


# ── Scores ─────────────────────────────────────────────────────────────────────

class ScoreSubmit(BaseModel):
    player_id: int
    hole: int = Field(ge=1, le=18)
    gross_score: int = Field(ge=1, le=15)


class ScoreBatch(BaseModel):
    scores: list[ScoreSubmit] = Field(min_length=1)


class ScoreOut(BaseModel):
    player_id: int
    player_name: str
    hole: int
    gross_score: int
    net_score: int
    strokes_received: int


# ── Settlements ────────────────────────────────────────────────────────────────

class SettlementOut(BaseModel):
    player_id: int
    player_name: str
    game_type: str
    amount: float
    description: Optional[str] = None


class SettlementSummary(BaseModel):
    player_id: int
    player_name: str
    total: float
    by_game: dict[str, float]


class PinVerify(BaseModel):
    pin: str
