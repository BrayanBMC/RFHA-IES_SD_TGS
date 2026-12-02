"""Módulo «Modo Exposición»: guía de demostración paso a paso, aislada del resto de la aplicación.

Todas las llamadas de la demostración usan la API real desde el navegador. Solo hay tres endpoints propios:
- aprobar un nodo de demostración (usa la clave del administrador, que vive en el servidor);
- informar de la cobertura de funcionalidades;
- entregar la clave del administrador al botón «Cargar ejemplo válido» de las pantallas de administración (se puede apagar).
Los poderes del módulo se limitan a nodos cuyo nombre empieza por «DEMO-»: no puede aprobar ni tocar universidades reales.
"""
import os
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse

from src.app import config
from src.app.exposicion.cobertura import COVERED, EXCLUDED
from src.app.models import NODE_ID_PATTERN, NodeApprovalResponse
from src.app.repositories import NodeRepository, get_node_repository
from src.app.routers.admin import approve_node

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEMO_PREFIX = "DEMO-"
PAGE_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; "
        "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}

router = APIRouter(prefix="/exposicion", tags=["Modo Exposición"])


@router.get("", include_in_schema=False)
async def page() -> FileResponse:
    return FileResponse(STATIC_DIR / "exposicion.html", headers=PAGE_HEADERS)


@router.post("/api/approve/{node_id}", response_model=NodeApprovalResponse)
def approve_demo_node(node_id: str, nodes: NodeRepository = Depends(get_node_repository)) -> NodeApprovalResponse:
    """Aprueba un nodo de la demostración (HU-02). Solo si su nombre empieza por «DEMO-»; la clave de administrador queda en el servidor."""
    node = nodes.get_node(node_id) if re.fullmatch(NODE_ID_PATTERN, node_id) else None
    if node is None:
        raise HTTPException(status_code=404, detail="Nodo no encontrado.")
    if not str(node.get("name", "")).startswith(DEMO_PREFIX):
        raise HTTPException(status_code=403, detail="El Modo Exposición solo puede aprobar nodos de demostración (nombre «DEMO-…»).")
    return approve_node(node_id, nodes)


@router.get("/api/ejemplo/clave-admin")
def example_admin_key(response: Response) -> dict:
    """Para el botón «Cargar ejemplo válido» de las pantallas de administración, que necesitan la clave del administrador.

    Riesgo aceptado por el equipo (la clave ya está publicada en la documentación del proyecto universitario).
    Se apaga con la variable de entorno EXPOSICION_CLAVE_ADMIN=0; entonces la clave se escribe a mano.
    """
    if os.getenv("EXPOSICION_CLAVE_ADMIN", "1") != "1" or not config.ADMIN_KEY:
        raise HTTPException(status_code=404, detail="No disponible: escriba la clave de administrador a mano.")
    response.headers["Cache-Control"] = "no-store"
    return {"admin_key": config.ADMIN_KEY}


@router.get("/api/cobertura")
def coverage() -> dict:
    """Funcionalidades de la API cubiertas por la demostración y las que se excluyen (con su motivo)."""
    return {"covered": COVERED, "excluded": EXCLUDED, "total": len(COVERED) + len(EXCLUDED)}
