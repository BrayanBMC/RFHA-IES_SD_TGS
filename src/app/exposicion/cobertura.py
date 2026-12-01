"""Qué funcionalidades de la API demuestra el Modo Exposición y cuáles quedan fuera (y por qué).

Una prueba automática compara este inventario con las rutas reales de la aplicación: si alguien agrega un endpoint y
no lo cubre ni lo excluye con un motivo, la prueba falla. «fragmento» es el texto de la ruta que el JavaScript de la
demostración usa de verdad (la prueba lo busca en el código).
"""

COVERED = {
    "GET /health": {"paso": "presentacion", "fragmento": "/health"},
    "GET /api/v1/nodes/active": {"paso": "presentacion", "fragmento": "/api/v1/nodes/active"},
    "POST /api/v1/nodes/register": {"paso": "preparar", "fragmento": "/api/v1/nodes/register"},
    "POST /api/v1/admin/nodes/{node_id}/approve": {"paso": "preparar", "fragmento": "/exposicion/api/approve/"},
    "POST /api/v1/node/sync-records": {"paso": "preparar", "fragmento": "/api/v1/node/sync-records"},
    "POST /api/v1/node/syllabus": {"paso": "syllabus", "fragmento": "/api/v1/node/syllabus"},
    "GET /api/v1/node/syllabus": {"paso": "syllabus", "fragmento": "/api/v1/node/syllabus"},
    "PUT /api/v1/node/homologation-rules": {"paso": "syllabus", "fragmento": "/api/v1/node/homologation-rules"},
    "GET /api/v1/syllabus/{node_id}/{code}": {"paso": "syllabus", "fragmento": "/api/v1/syllabus/"},
    "POST /api/v1/student/auth-token": {"paso": "consentimiento", "fragmento": "/api/v1/student/auth-token"},
    "GET /api/v1/federated/academic-history/{student_id}": {"paso": "consulta", "fragmento": "/api/v1/federated/academic-history/"},
    "GET /api/v1/federated/curriculum/{student_id}": {"paso": "consulta", "fragmento": "/api/v1/federated/curriculum/"},
    "GET /api/v1/federated/syllabus/{student_id}": {"paso": "homologacion", "fragmento": "/api/v1/federated/syllabus/"},
    "GET /api/v1/federated/homologation/{student_id}": {"paso": "homologacion", "fragmento": "/api/v1/federated/homologation/"},
    "POST /api/v1/student/tokens/list": {"paso": "revocacion", "fragmento": "/api/v1/student/tokens/list"},
    "POST /api/v1/student/tokens/{jti}/revoke": {"paso": "revocacion", "fragmento": "/revoke"},
    "GET /api/v1/audit/logs": {"paso": "auditoria", "fragmento": "/api/v1/audit/logs"},
}

EXCLUDED = {
    "GET /api/v1/admin/nodes": "Exige la clave del administrador general, que no se expone al navegador. Se muestra en la pantalla /admin.",
    "PATCH /api/v1/admin/nodes/{node_id}/status": "Exige la clave del administrador general (no sale del servidor). Se usa desde la pantalla /admin.",
    "GET /api/v1/admin/reports/network-summary": "Exige la clave del administrador general y descarga un PDF. Se muestra en la pantalla /reportes.",
}

# Rutas que no son funcionalidades de negocio: documentación automática, archivos estáticos y el propio módulo.
IGNORED_PREFIXES = ("/docs", "/redoc", "/openapi.json", "/static", "/exposicion")
