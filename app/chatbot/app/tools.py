"""Outils que l'agent IA peut appeler. Tous sont en lecture seule."""
import json
from collections.abc import Callable
from typing import Any

from app.datasources import PRIORITIES, DataSourceError, DataSources


def _obj(properties: dict | None = None) -> dict:
    return {"type": "object", "properties": properties or {}, "required": [], "additionalProperties": False}


TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_task_stats",
        "description": (
            "Statistiques globales des tâches de l'API : total, terminées, restantes, taux "
            "d'avancement, tâches restantes par priorité et titres des tâches urgentes (high) non terminées."
        ),
        "input_schema": _obj(),
    },
    {
        "name": "list_tasks",
        "description": (
            "Liste les tâches (id, titre, priorité, terminée, date de création). Filtres optionnels : "
            "done (true = terminées, false = à faire) et priority (low, medium, high)."
        ),
        "input_schema": _obj({
            "done": {"type": "boolean", "description": "true = terminées, false = restantes"},
            "priority": {"type": "string", "enum": list(PRIORITIES)},
        }),
    },
    {
        "name": "get_backend_health",
        "description": "État du microservice backend : version, environnement, et si la base de données répond (ready).",
        "input_schema": _obj(),
    },
    {
        "name": "get_metrics",
        "description": (
            "Métriques Prometheus du backend sur les 5 dernières minutes : backend_up (1 = up), "
            "requests_per_second, error_rate_5xx (ratio 0-1), client_errors_4xx_per_second, "
            "latency_p95_seconds. Une valeur null signifie pas encore de données."
        ),
        "input_schema": _obj(),
    },
    {
        "name": "get_active_alerts",
        "description": (
            "Alertes Prometheus en cours (pending ou firing) : nom, sévérité, résumé. "
            "SuspiciousClientErrors signale un possible scan ou une attaque."
        ),
        "input_schema": _obj(),
    },
]

TOOL_NAMES = {t["name"] for t in TOOLS}

# Même outils au format attendu par Ollama (format "function calling" type OpenAI)
OLLAMA_TOOLS: list[dict[str, Any]] = [
    {"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["input_schema"]}}
    for t in TOOLS
]


def _runners(sources: DataSources) -> dict[str, Callable[[dict], Any]]:
    return {
        "get_task_stats": lambda _: sources.task_stats(),
        "list_tasks": lambda args: sources.list_tasks(
            done=args.get("done") if isinstance(args.get("done"), bool) else None,
            priority=args.get("priority") if args.get("priority") in PRIORITIES else None,
        ),
        "get_backend_health": lambda _: sources.backend_health(),
        "get_metrics": lambda _: sources.metrics(),
        "get_active_alerts": lambda _: sources.active_alerts(),
    }


def execute_tool(sources: DataSources, name: str, args: dict | None) -> tuple[str, bool]:
    """Exécute un outil. Retourne (résultat JSON, is_error)."""
    if name not in TOOL_NAMES:
        return json.dumps({"error": f"outil inconnu : {name}"}), True
    try:
        result = _runners(sources)[name](args if isinstance(args, dict) else {})
        return json.dumps(result, ensure_ascii=False, default=str), False
    except DataSourceError as exc:
        return json.dumps({"error": str(exc)}, ensure_ascii=False), True
