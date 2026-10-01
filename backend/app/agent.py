from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from datetime import datetime, timezone
from app.auth import require_auth

from app.config import settings

security = HTTPBearer()

stations = {}

weight_requests = {}

router = APIRouter(prefix="/agent", tags=["agent"])


class AgentStatus(BaseModel):
    station_id: str
    balance_mode: str
    printer_mode: str
    weight_kg: float


def require_agent_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    if credentials.credentials != settings.agent_token:
        raise HTTPException(
            status_code=401,
            detail="Token de agente inválido",
        )


@router.post("/status")
def receive_agent_status(
    status: AgentStatus,
    _: None = Depends(require_agent_token),
):

    stations[status.station_id] = {
    "station_id": status.station_id,
    "balance_mode": status.balance_mode,
    "printer_mode": status.printer_mode,
    "weight_kg": status.weight_kg,
    "last_seen": datetime.now(timezone.utc),
    }

    return {
        "message": "Estado recibido correctamente",
        "station_id": status.station_id,
    }

@router.get("/stations/{station_id}")
def get_station_status(
    station_id: str,
    username: str = Depends(require_auth),
):
    station = stations.get(station_id)

    if station is None:
        return {
            "station_id": station_id,
            "connected": False,
        }

    now = datetime.now(timezone.utc)

    seconds_since_last_seen = (
        now - station["last_seen"]
    ).total_seconds()

    connected = seconds_since_last_seen <= 30

    return {
        "station_id": station["station_id"],
        "connected": connected,
        "balance_mode": station["balance_mode"],
        "printer_mode": station["printer_mode"],
        "weight_kg": station["weight_kg"],
        "last_seen": station["last_seen"],
    }

@router.post("/stations/{station_id}/weight-request")
def request_weight(
    station_id: str,
    username: str = Depends(require_auth),
):
    weight_requests[station_id] = {
        "status": "pending",
        "weight_kg": None,
    }

    return {
        "message": "Solicitud de peso creada",
        "station_id": station_id,
        "status": "pending",
    }

@router.get("/stations/{station_id}/weight-request")
def get_weight_request(
    station_id: str,
    username: str = Depends(require_auth),
):
    request = weight_requests.get(station_id)

    if request is None:
        return {
            "station_id": station_id,
            "status": "none",
            "weight_kg": None,
        }

    return {
        "station_id": station_id,
        "status": request["status"],
        "weight_kg": request["weight_kg"],
    }

@router.get("/weight-request/next")
def get_next_weight_request(
    station_id: str,
    _: None = Depends(require_agent_token),
):
    request = weight_requests.get(station_id)

    if request is None:
        return {
            "request": None,
        }

    if request["status"] != "pending":
        return {
            "request": None,
        }

    request["status"] = "processing"

    return {
        "request": {
            "station_id": station_id,
            "status": "processing",
        }
    }

class WeightResult(BaseModel):
    weight_kg: float    

@router.post("/weight-request/complete")
def complete_weight_request(
    station_id: str,
    result: WeightResult,
    _: None = Depends(require_agent_token),
):
    request = weight_requests.get(station_id)

    if request is None:
        raise HTTPException(
            status_code=404,
            detail="No existe una solicitud de peso",
        )

    request["status"] = "completed"
    request["weight_kg"] = result.weight_kg

    return {
        "message": "Peso recibido correctamente",
        "station_id": station_id,
        "status": "completed",
        "weight_kg": result.weight_kg,
    }    