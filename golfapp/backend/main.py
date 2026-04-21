"""
GolfApp — FastAPI application entry point.

Estructura de rutas:
  GET  /                        → SPA shell (index.html)
  GET  /api/players             → listar jugadores
  POST /api/players             → crear jugador
  ...  /api/rounds/**           → gestión de rondas
  ...  /api/rounds/{id}/scores  → scores
  GET  /api/rounds/{id}/leaderboard
  POST /api/rounds/{id}/settlements/calculate
  GET  /api/courses             → listar canchas

Arrancar:
  cd golfapp
  uvicorn backend.main:app --reload --port 8000
"""

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.database import init_db, get_db, rows_to_list
from backend.routers import players, rounds, scores, settlements, settings

# ── App ────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="GolfApp API",
    description="Sistema de scores y apuestas para grupo privado de golf",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Startup ────────────────────────────────────────────────────────────────────

@app.on_event("startup")
def startup():
    init_db()


# ── API Routers ────────────────────────────────────────────────────────────────

app.include_router(players.router,    prefix="/api")
app.include_router(rounds.router,     prefix="/api")
app.include_router(scores.router,     prefix="/api")
app.include_router(settlements.router,prefix="/api")
app.include_router(settings.router,   prefix="/api")


# ── Courses endpoint (simple, sin router separado) ─────────────────────────────

@app.get("/api/courses")
def list_courses():
    with get_db() as db:
        rows = rows_to_list(
            db.execute("SELECT id, name, rating, slope, par FROM courses ORDER BY name").fetchall()
        )
        return rows


@app.get("/api/courses/{course_id}")
def get_course(course_id: int):
    with get_db() as db:
        row = db.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Cancha no encontrada")
        d = dict(row)
        d["hole_handicaps"] = json.loads(d["hole_handicaps"])
        d["hole_pars"] = json.loads(d["hole_pars"])
        return d


# ── Frontend estático ──────────────────────────────────────────────────────────

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str = ""):
        """Sirve index.html para cualquier ruta no-API (SPA routing)."""
        if full_path.startswith("api/"):
            raise HTTPException(404)
        index = FRONTEND_DIR / "index.html"
        if index.exists():
            return FileResponse(str(index))
        raise HTTPException(404, "Frontend no encontrado")
