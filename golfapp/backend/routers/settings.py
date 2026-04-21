"""Rutas /api/settings — configuración global de la app (PIN administrador)."""
from fastapi import APIRouter, HTTPException
from backend.database import get_db, row_to_dict
from backend.models import PinVerify

router = APIRouter(prefix="/settings", tags=["settings"])


def _get_admin_pin(db) -> str:
    row = row_to_dict(db.execute("SELECT value FROM settings WHERE key='admin_pin'").fetchone())
    return row["value"] if row else "1234"


@router.post("/verify-admin-pin")
def verify_admin_pin(body: PinVerify):
    """Verifica el PIN global de administrador."""
    with get_db() as db:
        stored = _get_admin_pin(db)
        if not stored:
            return {"valid": True, "message": "Sin PIN configurado"}
        valid = stored == body.pin
        return {"valid": valid, "message": "OK" if valid else "PIN incorrecto"}


@router.post("/set-admin-pin")
def set_admin_pin(body: dict):
    """Cambia el PIN de administrador (requiere PIN actual)."""
    current = body.get("current_pin", "")
    new_pin = body.get("new_pin", "").strip()

    if not new_pin:
        raise HTTPException(400, "El nuevo PIN no puede estar vacío")
    if len(new_pin) > 20:
        raise HTTPException(400, "El PIN no puede tener más de 20 caracteres")

    with get_db() as db:
        stored = _get_admin_pin(db)
        if stored and stored != current:
            raise HTTPException(403, "PIN actual incorrecto")
        db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('admin_pin', ?)",
            (new_pin,),
        )
        return {"message": "PIN actualizado correctamente"}
