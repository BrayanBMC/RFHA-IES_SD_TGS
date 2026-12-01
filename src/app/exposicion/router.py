"""Módulo «Modo Exposición»: guía de demostración paso a paso, aislada del resto de la aplicación.

Todas las llamadas de la demostración usan la API real desde el navegador. Solo hay dos endpoints propios:
- aprobar un nodo de demostración (requiere la clave del administrador, que vive en el servidor y nunca llega al navegador);
- informar de la cobertura de funcionalidades.
Los poderes del módulo se limitan a nodos cuyo nombre empieza por «DEMO-»: no puede aprobar ni tocar universidades reales.
"""
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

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


@router.get("/api/cobertura")
def coverage() -> dict:
    """Funcionalidades de la API cubiertas por la demostración y las que se excluyen (con su motivo)."""
    return {"covered": COVERED, "excluded": EXCLUDED, "total": len(COVERED) + len(EXCLUDED)}
