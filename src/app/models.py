from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PENDING_STATUS = "PENDIENTE_APROBACION"
ACTIVE_STATUS = "ACTIVO"
HOURS_PER_CREDIT = 48  # Decreto 1330 de 2019: un crédito equivale a 48 horas de trabajo del estudiante
NODE_ID_PATTERN = r"^IES-[A-F0-9]{8}$"


class NodeRegistration(BaseModel):
    """Datos que envía la universidad al solicitar su alta como nodo (HU-01)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    nit: str = Field(pattern=r"^\d{6,12}(-\d)?$", examples=["899999063-3"])
    name: str = Field(min_length=3, max_length=200, examples=["Universidad Nacional de Colombia"])
    domain: str = Field(
        pattern=r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$",
        max_length=253,
        examples=["unal.edu.co"],
    )
    contact_email: str = Field(
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254, examples=["admisiones@unal.edu.co"]
    )

    @field_validator("domain", "contact_email", mode="before")
    @classmethod
    def to_lower(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class NodeRegistrationResponse(BaseModel):
    node_id: str
    status: str
    message: str


# ---------------------------------------------------------------- HU-02: aprobación del nodo


class NodeSummary(BaseModel):
    """Lo que ve el administrador de cada nodo. Nunca incluye la clave ni su hash."""

    node_id: str
    nit: str
    name: str
    domain: str
    contact_email: str
    status: str
    created_at: str


class NodeListResponse(BaseModel):
    nodes: list[NodeSummary]


class NodeApprovalResponse(BaseModel):
    node_id: str
    status: str
    api_key: str
    message: str


class ActiveNode(BaseModel):
    node_id: str
    name: str


class ActiveNodesResponse(BaseModel):
    nodes: list[ActiveNode]


# ---------------------------------------------------------------- HU-03: sincronización de historiales


class Course(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    code: str = Field(min_length=1, max_length=20, examples=["165-301"])
    name: str = Field(min_length=1, max_length=150, examples=["Sistemas Distribuidos"])
    credits: int = Field(ge=0, le=20, examples=[3])
    grade: float | None = Field(default=None, ge=0, le=5, examples=[4.8])  # None = en curso
    semester: str = Field(pattern=r"^\d{4}-[1-3]$", examples=["2026-1"])
    # Versión del syllabus de la IES vigente cuando se cursó (HU-12). Opcional: los historiales viejos no la traen.
    syllabus_version: int | None = Field(default=None, ge=1, examples=[1])
    withdrawn: bool = False  # asignatura retirada: no cuenta como aprobada ni reprobada


class StudentRecord(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    student_id: str = Field(pattern=r"^\d{6,15}$", examples=["20262678029"])
    document_number: str = Field(pattern=r"^\d{5,15}$", examples=["1012345678"])
    full_name: str = Field(min_length=3, max_length=200)
    program: str = Field(min_length=3, max_length=200)
    academic_status: Literal["ACTIVO", "GRADUADO", "RETIRADO"] = "ACTIVO"
    # Clave inicial del estudiante para el portal (HU-04). Solo se guarda su hash.
    password: str | None = Field(default=None, min_length=8, max_length=72)
    courses: list[Course] = Field(max_length=80)


class SyncRequest(BaseModel):
    records: list[StudentRecord] = Field(min_length=1, max_length=100)


class SyncResponse(BaseModel):
    node_id: str
    received: int
    created: int
    updated: int


# ---------------------------------------------------------------- HU-04 y HU-05: token del estudiante


class StudentCredentials(BaseModel):
    document_number: str = Field(pattern=r"^\d{5,15}$")
    password: str = Field(min_length=1, max_length=72)


SCOPES = ("historial", "syllabus", "homologacion")


class TokenRequest(StudentCredentials):
    target_node_id: str = Field(pattern=NODE_ID_PATTERN, examples=["IES-1A2B3C4D"])
    # Alcance del permiso (HU-13). Por defecto solo el historial, como antes.
    scopes: list[Literal["historial", "syllabus", "homologacion"]] = Field(default=["historial"], min_length=1, max_length=3)


class TokenResponse(BaseModel):
    student_auth_token: str
    jti: str
    audience: str
    origin: str
    expires_in: int
    expires_at: str


class TokenInfo(BaseModel):
    jti: str
    audience: str
    audience_name: str | None = None
    issued_at: str
    expires_at: str
    status: Literal["ACTIVO", "REVOCADO", "EXPIRADO"]


class TokenListResponse(BaseModel):
    tokens: list[TokenInfo]


class RevokeResponse(BaseModel):
    jti: str
    status: Literal["REVOCADO"]
    message: str


# ---------------------------------------------------------------- HU-09: auditoría e inmutabilidad


class AuditLogEntry(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    log_id: str
    timestamp: str
    consulting_node_id: str
    target_student_id: str
    origin_node_id: str | None = None
    outcome: Literal["SUCCESS", "DENIED", "ERROR"]
    reason: str | None = None
    data_source: Literal["Primary", "Replica", "None"] = "None"
    client_ip: str | None = None


class AuditLogListResponse(BaseModel):
    logs: list[AuditLogEntry]
    total: int


# ---------------------------------------------------------------- HU-11 a HU-14: syllabus y homologación


class Evaluation(BaseModel):
    activity: str = Field(min_length=2, max_length=100, examples=["Parcial 1"])
    weight: int = Field(ge=1, le=100, examples=[30])


class SyllabusUnit(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    weeks: str = Field(max_length=20, examples=["1-4"])
    topics: list[str] = Field(min_length=1, max_length=15)


class Syllabus(BaseModel):
    """Syllabus (microcurrículo) de una asignatura de una IES. Cada IES conserva y publica el suyo."""

    model_config = ConfigDict(str_strip_whitespace=True)

    code: str = Field(min_length=1, max_length=20, examples=["TEL-301"])
    name: str = Field(min_length=3, max_length=150)
    faculty: str = Field(min_length=3, max_length=150)
    program: str = Field(min_length=3, max_length=200)
    semester: int = Field(ge=1, le=12)
    kind: Literal["OBLIGATORIA", "ELECTIVA", "INSTITUCIONAL"]
    credits: int = Field(ge=1, le=12)
    direct_hours: int = Field(ge=0, le=600)  # trabajo directo (con acompañamiento)
    independent_hours: int = Field(ge=0, le=600)  # trabajo independiente
    prerequisites: list[str] = Field(default_factory=list, max_length=6)
    corequisites: list[str] = Field(default_factory=list, max_length=6)
    description: str = Field(min_length=10, max_length=1500)
    learning_outcomes: list[str] = Field(min_length=1, max_length=10)
    units: list[SyllabusUnit] = Field(min_length=1, max_length=16)
    methodology: str = Field(min_length=5, max_length=1000)
    evaluation: list[Evaluation] = Field(min_length=1, max_length=12)
    bibliography: list[str] = Field(min_length=1, max_length=12)
    language: str = Field(default="es", max_length=5)
    modality: Literal["PRESENCIAL", "VIRTUAL", "HIBRIDA"] = "PRESENCIAL"
    version: int = Field(default=1, ge=1)
    valid_from: int = Field(ge=1990, le=2100, examples=[2024])  # año desde el que rige
    valid_until: int | None = Field(default=None, ge=1990, le=2100)  # None = vigente
    synthetic: bool = True  # datos de prueba, no oficiales de ninguna universidad

    @model_validator(mode="after")
    def check_consistency(self):
        if self.direct_hours + self.independent_hours != self.credits * HOURS_PER_CREDIT:
            raise ValueError(f"las horas deben sumar créditos × {HOURS_PER_CREDIT}")
        if sum(e.weight for e in self.evaluation) != 100:
            raise ValueError("los porcentajes de evaluación deben sumar 100")
        if self.code in self.prerequisites or self.code in self.corequisites:
            raise ValueError("una asignatura no puede ser requisito de sí misma")
        if self.valid_until is not None and self.valid_until < self.valid_from:
            raise ValueError("valid_until no puede ser anterior a valid_from")
        return self


class SyllabusSync(BaseModel):
    syllabi: list[Syllabus] = Field(min_length=1, max_length=100)


class SyllabusSyncResponse(BaseModel):
    node_id: str
    received: int
    created: int
    updated: int


class HomologationRules(BaseModel):
    """Reglas de reconocimiento de asignaturas de UNA IES (cada una define las suyas, Ley 30 de 1992)."""

    min_similarity: float = Field(default=0.6, ge=0, le=1)  # coincidencia mínima para sugerir reconocimiento total
    partial_similarity: float = Field(default=0.35, ge=0, le=1)  # coincidencia mínima para sugerir reconocimiento parcial
    credit_tolerance: int = Field(default=1, ge=0, le=6)  # diferencia de créditos aceptada
    min_grade: float = Field(default=3.0, ge=0, le=5)  # nota mínima de la asignatura cursada
    max_age_years: int = Field(default=10, ge=1, le=40)  # antigüedad máxima de la asignatura

    @model_validator(mode="after")
    def check_thresholds(self):
        if self.partial_similarity > self.min_similarity:
            raise ValueError("partial_similarity no puede superar min_similarity")
        return self
