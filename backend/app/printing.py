from itertools import count

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from app.agent import require_agent_token

from app.auth import require_auth


router = APIRouter(prefix="/print", tags=["print"])


class LabelData(BaseModel):
    cliente: str
    op_nro: str
    codigo: str
    producto: str
    maquina: str
    turno: str
    operario: str
    nro_paquete_bobina: str
    peso_kg: str


print_jobs = []
job_id_counter = count(1)


@router.post("")
def print_label(
    label: LabelData,
    username: str = Depends(require_auth),
):
    job = {
        "id": next(job_id_counter),
        "station_id": "film-5",
        "status": "pending",
        "label": label.model_dump(),
    }

    print_jobs.append(job)

    return {
        "message": "Etiqueta enviada a la cola de impresión",
        "job_id": job["id"],
        "status": job["status"],
    }

@router.get("/jobs")
def get_print_jobs(
    username: str = Depends(require_auth),
):
    return {
        "jobs": print_jobs,
    }

@router.get("/next")
def get_next_print_job(
    station_id: str = Query(...),
    _: None = Depends(require_agent_token),
):
    for job in print_jobs:
        if (
            job["station_id"] == station_id
            and job["status"] == "pending"
        ):
            job["status"] = "processing"

            return {
                "job": job,
            }

    return {
        "job": None,
    }

@router.post("/{job_id}/complete")
def complete_print_job(
    job_id: int,
    _: None = Depends(require_agent_token),
):
    for job in print_jobs:
        if job["id"] == job_id:
            job["status"] = "completed"

            return {
                "message": "Trabajo completado correctamente",
                "job_id": job_id,
                "status": "completed",
            }

    return {
        "message": "Trabajo no encontrado",
        "job_id": job_id,
    }

@router.post("/{job_id}/fail")
def fail_print_job(
    job_id: int,
    _: None = Depends(require_agent_token),
):
    for job in print_jobs:
        if job["id"] == job_id:
            job["status"] = "failed"

            return {
                "message": "Trabajo marcado como fallido",
                "job_id": job_id,
                "status": "failed",
            }

    return {
        "message": "Trabajo no encontrado",
        "job_id": job_id,
    }    