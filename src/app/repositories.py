"""Repositorios: una interfaz mínima por tabla, cada una con dos implementaciones (memoria y DynamoDB).

- NodesTable   (HU-01, HU-02): nodos institucionales y el hash de su API Key.
- RecordsTable (HU-03): historiales sincronizados por los nodos.
- TokensTable  (HU-04, HU-05): tokens emitidos al estudiante; `revoked` = lista negra.
"""
import json
import threading
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from functools import lru_cache
from typing import Protocol

from src.app import config
from src.app.models import PENDING_STATUS


class DuplicateNitError(Exception):
    """Ya existe un nodo registrado con ese NIT."""


# ---------------------------------------------------------------- utilidades


def _new_node(data: dict) -> dict:
    return {
        "node_id": "IES-" + uuid.uuid4().hex[:8].upper(),
        "status": PENDING_STATUS,
        "created_at": datetime.now(timezone.utc).isoformat(),
        **data,
    }


def _to_dynamo(item: dict) -> dict:
    """DynamoDB no acepta float: se convierten a Decimal."""
    return json.loads(json.dumps(item), parse_float=Decimal)


def _scan_all(table, **kwargs) -> list[dict]:
    """Scan con paginación. Los catálogos de este proyecto son pequeños, así que no se crean índices."""
    items: list[dict] = []
    response = table.scan(**kwargs)
    items += response.get("Items", [])
    while "LastEvaluatedKey" in response:
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"], **kwargs)
        items += response.get("Items", [])
    return items


def _dynamo_table(name: str):
    import boto3

    return boto3.resource("dynamodb").Table(name)


# ---------------------------------------------------------------- nodos


class NodeRepository(Protocol):
    def create_node(self, data: dict) -> dict: ...

    def get_node(self, node_id: str) -> dict | None: ...

    def list_nodes(self, status: str | None = None) -> list[dict]: ...

    def update_node(self, node_id: str, fields: dict) -> dict: ...

    def find_by_api_key_hash(self, api_key_hash: str) -> dict | None: ...


class InMemoryNodeRepository:
    def __init__(self) -> None:
        self._nodes: dict[str, dict] = {}

    def create_node(self, data: dict) -> dict:
        if any(n["nit"] == data["nit"] for n in self._nodes.values()):
            raise DuplicateNitError(data["nit"])
        node = _new_node(data)
        self._nodes[node["node_id"]] = node
        return node

    def get_node(self, node_id: str) -> dict | None:
        return self._nodes.get(node_id)

    def list_nodes(self, status: str | None = None) -> list[dict]:
        nodes = [n for n in self._nodes.values() if status is None or n["status"] == status]
        return sorted(nodes, key=lambda n: n["created_at"])

    def update_node(self, node_id: str, fields: dict) -> dict:
        self._nodes[node_id].update(fields)
        return self._nodes[node_id]

    def find_by_api_key_hash(self, api_key_hash: str) -> dict | None:
        return next((n for n in self._nodes.values() if n.get("api_key_hash") == api_key_hash), None)


class DynamoNodeRepository:
    """Tabla NodesTable con clave de partición `node_id`."""

    def __init__(self, table_name: str) -> None:
        self._table = _dynamo_table(table_name)

    def create_node(self, data: dict) -> dict:
        from boto3.dynamodb.conditions import Attr

        if _scan_all(self._table, FilterExpression=Attr("nit").eq(data["nit"])):
            raise DuplicateNitError(data["nit"])
        node = _new_node(data)
        self._table.put_item(Item=node, ConditionExpression="attribute_not_exists(node_id)")
        return node

    def get_node(self, node_id: str) -> dict | None:
        return self._table.get_item(Key={"node_id": node_id}).get("Item")

    def list_nodes(self, status: str | None = None) -> list[dict]:
        from boto3.dynamodb.conditions import Attr

        kwargs = {"FilterExpression": Attr("status").eq(status)} if status else {}
        return sorted(_scan_all(self._table, **kwargs), key=lambda n: n["created_at"])

    def update_node(self, node_id: str, fields: dict) -> dict:
        names = {f"#{k}": k for k in fields}
        values = {f":{k}": v for k, v in _to_dynamo(fields).items()}  # DynamoDB no acepta float
        expression = "SET " + ", ".join(f"#{k} = :{k}" for k in fields)
        response = self._table.update_item(
            Key={"node_id": node_id},
            UpdateExpression=expression,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
            ConditionExpression="attribute_exists(node_id)",
            ReturnValues="ALL_NEW",
        )
        return response["Attributes"]

    def find_by_api_key_hash(self, api_key_hash: str) -> dict | None:
        from boto3.dynamodb.conditions import Attr

        found = _scan_all(self._table, FilterExpression=Attr("api_key_hash").eq(api_key_hash))
        return found[0] if found else None


@lru_cache(maxsize=1)
def get_node_repository() -> NodeRepository:
    if config.REPOSITORY_BACKEND == "dynamodb":
        return DynamoNodeRepository(config.NODES_TABLE)
    return InMemoryNodeRepository()


# ---------------------------------------------------------------- historiales (HU-03)


def record_key(node_id: str, student_id: str) -> str:
    return f"{node_id}#{student_id}"


class RecordRepository(Protocol):
    def get(self, node_id: str, student_id: str) -> dict | None: ...

    def upsert(self, item: dict) -> None: ...

    def find_by_document(self, document_number: str) -> list[dict]: ...


class InMemoryRecordRepository:
    def __init__(self) -> None:
        self._items: dict[str, dict] = {}

    def get(self, node_id: str, student_id: str) -> dict | None:
        return self._items.get(record_key(node_id, student_id))

    def upsert(self, item: dict) -> None:
        self._items[item["record_key"]] = item

    def find_by_document(self, document_number: str) -> list[dict]:
        return [i for i in self._items.values() if i["document_number"] == document_number]


class DynamoRecordRepository:
    """Tabla RecordsTable con clave `record_key` = `<node_id>#<student_id>` (upsert por clave, B12)."""

    def __init__(self, table_name: str) -> None:
        self._table = _dynamo_table(table_name)

    def get(self, node_id: str, student_id: str) -> dict | None:
        return self._table.get_item(Key={"record_key": record_key(node_id, student_id)}).get("Item")

    def upsert(self, item: dict) -> None:
        """PutItem con control de concurrencia optimista (SD-01 Mitigación).

        Si ya existe un registro para esta clave (record_key) con un synced_at más reciente
        que el del ítem entrante, rechaza la escritura para evitar sobreescrituras conflictivas.
        En caso de ConditionalCheckFailedException, lanza ValueError — el router convierte esto en 409.
        """
        from boto3.dynamodb.conditions import Attr
        from botocore.exceptions import ClientError

        new_synced_at = item.get("synced_at", "")
        try:
            self._table.put_item(
                Item=_to_dynamo(item),
                # Escribe si: (a) no existe, o (b) synced_at del existente <= nuevo synced_at
                ConditionExpression=(
                    Attr("record_key").not_exists() |
                    Attr("synced_at").lte(new_synced_at)
                ),
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise ValueError(
                    f"Conflicto de escritura concurrente en {item.get('record_key')}: "
                    "el registro en la base es más reciente. Re-sincroniza para obtener la versión actual."
                ) from exc
            raise

    def find_by_document(self, document_number: str) -> list[dict]:
        from boto3.dynamodb.conditions import Attr

        return _scan_all(self._table, FilterExpression=Attr("document_number").eq(document_number))


@lru_cache(maxsize=1)
def get_record_repository() -> RecordRepository:
    if config.REPOSITORY_BACKEND == "dynamodb":
        return DynamoRecordRepository(config.RECORDS_TABLE)
    return InMemoryRecordRepository()


# ---------------------------------------------------------------- tokens y lista negra (HU-04, HU-05)


class TokenRepository(Protocol):
    def put(self, item: dict) -> None: ...

    def get(self, jti: str) -> dict | None: ...

    def list_by_document(self, document_number: str) -> list[dict]: ...

    def revoke(self, jti: str) -> None: ...

    def count_attempt(self, key: str, ttl: int) -> int: ...


class InMemoryTokenRepository:
    def __init__(self) -> None:
        self._items: dict[str, dict] = {}
        self._lock = threading.Lock()

    def count_attempt(self, key: str, ttl: int) -> int:
        """Suma 1 al contador de intentos de forma atómica y devuelve el nuevo valor."""
        with self._lock:
            item = self._items.setdefault(key, {"jti": key, "failures": 0, "locked_until": 0})
            item["failures"] = int(item["failures"]) + 1
            item["ttl"] = ttl
            return item["failures"]

    def put(self, item: dict) -> None:
        self._items[item["jti"]] = item

    def get(self, jti: str) -> dict | None:
        return self._items.get(jti)

    def list_by_document(self, document_number: str) -> list[dict]:
        # los registros LOCK#<cédula> (contador de intentos) no son tokens y no tienen cédula propia
        found = [i for i in self._items.values() if i.get("document_number") == document_number]
        return sorted(found, key=lambda i: i["issued_at"], reverse=True)

    def revoke(self, jti: str) -> None:
        self._items[jti]["revoked"] = True


class DynamoTokenRepository:
    """Tabla TokensTable con clave `jti`. El atributo `ttl` (= exp del token) hace que DynamoDB borre el registro al vencer."""

    def __init__(self, table_name: str) -> None:
        self._table = _dynamo_table(table_name)

    def put(self, item: dict) -> None:
        self._table.put_item(Item=_to_dynamo(item))

    def get(self, jti: str) -> dict | None:
        return self._table.get_item(Key={"jti": jti}).get("Item")

    def count_attempt(self, key: str, ttl: int) -> int:
        """UpdateItem con ADD: DynamoDB suma de forma atómica aunque lleguen peticiones simultáneas."""
        response = self._table.update_item(
            Key={"jti": key},
            UpdateExpression="ADD failures :one SET #ttl = :ttl, locked_until = if_not_exists(locked_until, :zero)",
            ExpressionAttributeNames={"#ttl": "ttl"},  # «ttl» es palabra reservada de DynamoDB
            ExpressionAttributeValues={":one": 1, ":ttl": ttl, ":zero": 0},
            ReturnValues="UPDATED_NEW",
        )
        return int(response["Attributes"]["failures"])

    def list_by_document(self, document_number: str) -> list[dict]:
        from boto3.dynamodb.conditions import Attr

        found = _scan_all(self._table, FilterExpression=Attr("document_number").eq(document_number))
        return sorted(found, key=lambda i: i["issued_at"], reverse=True)

    def revoke(self, jti: str) -> None:
        self._table.update_item(
            Key={"jti": jti},
            UpdateExpression="SET revoked = :t",
            ExpressionAttributeValues={":t": True},
            ConditionExpression="attribute_exists(jti)",
        )


@lru_cache(maxsize=1)
def get_token_repository() -> TokenRepository:
    if config.REPOSITORY_BACKEND == "dynamodb":
        return DynamoTokenRepository(config.TOKENS_TABLE)
    return InMemoryTokenRepository()


# ---------------------------------------------------------------- réplicas (HU-08)


@lru_cache(maxsize=1)
def get_replica_repository() -> RecordRepository:
    if config.REPOSITORY_BACKEND == "dynamodb":
        return DynamoRecordRepository(config.REPLICAS_TABLE)
    return InMemoryRecordRepository()


# ---------------------------------------------------------------- auditoría (HU-09)


class AuditRepository(Protocol):
    def record_log(self, entry: dict) -> dict: ...

    def list_logs(self, node_id: str | None = None, limit: int = 50) -> list[dict]: ...


class InMemoryAuditRepository:
    def __init__(self) -> None:
        self._logs: list[dict] = []

    def record_log(self, entry: dict) -> dict:
        self._logs.append(entry)
        return entry

    def list_logs(self, node_id: str | None = None, limit: int = 50) -> list[dict]:
        logs = self._logs
        if node_id:
            logs = [l for l in logs if l.get("consulting_node_id") == node_id or l.get("origin_node_id") == node_id]
        return sorted(logs, key=lambda l: l.get("timestamp", ""), reverse=True)[:limit]


class DynamoAuditRepository:
    """Tabla AuditLogsTable con clave de partición `log_id` (inmutable, solo PutItem)."""

    def __init__(self, table_name: str) -> None:
        self._table = _dynamo_table(table_name)

    def record_log(self, entry: dict) -> dict:
        self._table.put_item(Item=_to_dynamo(entry))
        return entry

    def list_logs(self, node_id: str | None = None, limit: int = 50) -> list[dict]:
        from boto3.dynamodb.conditions import Attr

        kwargs = {}
        if node_id:
            kwargs["FilterExpression"] = Attr("consulting_node_id").eq(node_id) | Attr("origin_node_id").eq(node_id)
        items = _scan_all(self._table, **kwargs)
        return sorted(items, key=lambda l: l.get("timestamp", ""), reverse=True)[:limit]


@lru_cache(maxsize=1)
def get_audit_repository() -> AuditRepository:
    if config.REPOSITORY_BACKEND == "dynamodb":
        return DynamoAuditRepository(config.AUDIT_TABLE)
    return InMemoryAuditRepository()


# ---------------------------------------------------------------- syllabus (HU-11 a HU-14)


def syllabus_key(node_id: str, code: str, version: int) -> str:
    return f"{node_id}#{code}#{int(version):03d}"


class SyllabusRepository(Protocol):
    def upsert(self, item: dict) -> bool: ...

    def get(self, node_id: str, code: str, version: int) -> dict | None: ...

    def list_by_node(self, node_id: str) -> list[dict]: ...


class InMemorySyllabusRepository:
    def __init__(self) -> None:
        self._items: dict[str, dict] = {}

    def upsert(self, item: dict) -> bool:
        """Devuelve True si el syllabus era nuevo."""
        existed = item["syllabus_key"] in self._items
        self._items[item["syllabus_key"]] = item
        return not existed

    def get(self, node_id: str, code: str, version: int) -> dict | None:
        return self._items.get(syllabus_key(node_id, code, version))

    def list_by_node(self, node_id: str) -> list[dict]:
        return sorted((i for i in self._items.values() if i["node_id"] == node_id), key=lambda i: i["syllabus_key"])


class DynamoSyllabusRepository:
    """Tabla SyllabusTable con clave `syllabus_key` = `<node_id>#<código>#<versión>`. Cada IES publica solo el suyo."""

    def __init__(self, table_name: str) -> None:
        self._table = _dynamo_table(table_name)

    def upsert(self, item: dict) -> bool:
        previous = self._table.get_item(Key={"syllabus_key": item["syllabus_key"]}).get("Item")
        self._table.put_item(Item=_to_dynamo(item))
        return previous is None

    def get(self, node_id: str, code: str, version: int) -> dict | None:
        return self._table.get_item(Key={"syllabus_key": syllabus_key(node_id, code, version)}).get("Item")

    def list_by_node(self, node_id: str) -> list[dict]:
        from boto3.dynamodb.conditions import Attr

        return sorted(
            _scan_all(self._table, FilterExpression=Attr("node_id").eq(node_id)), key=lambda i: i["syllabus_key"]
        )


@lru_cache(maxsize=1)
def get_syllabus_repository() -> SyllabusRepository:
    if config.REPOSITORY_BACKEND == "dynamodb":
        return DynamoSyllabusRepository(config.SYLLABUS_TABLE)
    return InMemorySyllabusRepository()
