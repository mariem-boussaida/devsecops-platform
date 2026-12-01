"""Mode hors-ligne : détection d'intention par mots-clés, sans LLM.

Utilisé quand aucune clé API n'est configurée ou quand le LLM est indisponible.
Il interroge les mêmes outils que l'agent IA et formate la réponse en français.
"""
import json
import re
import unicodedata

from app.datasources import DataSources
from app.tools import execute_tool

HELP = (
    "Je suis l'assistant de la plateforme DevSecOps. Je peux répondre à des questions comme :\n"
    "• « Combien de tâches reste-t-il ? »\n"
    "• « Quelles sont les tâches urgentes ? »\n"
    "• « Le backend est-il en bonne santé ? »\n"
    "• « Quelle est la latence de l'API ? »\n"
    "• « Y a-t-il des alertes de sécurité ? »"
)

# Mots-clés (sans accents, en minuscules). Quelques mots en derja tunisienne aussi.
INTENTS: list[tuple[str, tuple[str, ...]]] = [
    ("alerts", ("alerte", "alert", "attaque", "securite", "suspect", "incident", "scan", "intrusion")),
    ("metrics", ("metrique", "latence", "performance", "requete", "trafic", "erreur", "lent", "p95", "charge")),
    ("health", ("sante", "health", "etat", "disponible", "marche", "fonctionne", "base de donnees", "ready", "up")),
    ("list", ("liste", "quelles", "lesquelles", "affiche", "montre", "urgent", "priorit", "chnowa", "anahom")),
    ("stats", ("combien", "nombre", "statistique", "avancement", "reste", "total", "resume", "9adech", "qadech")),
    ("help", ("aide", "help", "bonjour", "salut", "aslema", "que peux", "quoi faire")),
]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def detect_intent(message: str) -> str:
    text = normalize(message)
    words = set(re.findall(r"[a-z0-9]+", text))
    for intent, keywords in INTENTS:
        for kw in keywords:
            # mot court -> mot entier ("up"), sinon préfixe/sous-chaîne ("priorit" -> "prioritaires")
            if (len(kw) <= 3 and kw in words) or (len(kw) > 3 and kw in text):
                return intent
    return "help"


def task_filters(message: str) -> dict:
    text = normalize(message)
    args: dict = {}
    if re.search(r"basse|\blow\b|faible", text):
        args["priority"] = "low"
    elif re.search(r"moyenne|medium", text):
        args["priority"] = "medium"
    elif re.search(r"urgent|haute|high|importante|priorit", text):
        args["priority"] = "high"
    if re.search(r"termin|fini(e|es)?\b|faites|complet|done", text) and not re.search(r"pas (encore )?(termin|fini)", text):
        args["done"] = True
    elif re.search(r"reste|a faire|en cours|restant|pas (encore )?(termin|fini)|todo", text):
        args["done"] = False
    return args


def _call(sources: DataSources, tool: str, args: dict | None = None) -> tuple[object, bool]:
    raw, is_error = execute_tool(sources, tool, args or {})
    return json.loads(raw), is_error


def _fmt_pct(x: float | None) -> str:
    return "pas de données" if x is None else f"{x * 100:.1f} %"


def answer(message: str, sources: DataSources) -> tuple[str, list[str]]:
    """Retourne (réponse, outils utilisés)."""
    intent = detect_intent(message)
    unavailable = "Désolé, le service {} est injoignable pour le moment."

    if intent == "stats":
        s, err = _call(sources, "get_task_stats")
        if err:
            return unavailable.format("backend"), ["get_task_stats"]
        lines = [
            f"Il y a {s['total']} tâches : {s['done']} terminées et {s['todo']} restantes "
            f"({_fmt_pct(s['completion_rate'])} d'avancement)."
        ]
        if s["todo_high_priority"]:
            lines.append("Tâches urgentes à faire : " + ", ".join(s["todo_high_priority"]) + ".")
        return "\n".join(lines), ["get_task_stats"]

    if intent == "list":
        args = task_filters(message)
        tasks, err = _call(sources, "list_tasks", args)
        if err:
            return unavailable.format("backend"), ["list_tasks"]
        if not tasks:
            return "Aucune tâche ne correspond à cette demande.", ["list_tasks"]
        shown = tasks[:15]
        body = "\n".join(
            f"• #{t['id']} {t['title']} ({t['priority']}{', terminée' if t['done'] else ''})" for t in shown
        )
        more = f"\n… et {len(tasks) - len(shown)} autres." if len(tasks) > len(shown) else ""
        return f"{len(tasks)} tâche(s) trouvée(s) :\n{body}{more}", ["list_tasks"]

    if intent == "health":
        h, _ = _call(sources, "get_backend_health")
        if h.get("status") == "down":
            return "⚠️ Le backend ne répond pas.", ["get_backend_health"]
        db = "la base de données répond" if h.get("ready") else "⚠️ la base de données ne répond pas"
        return (
            f"Le backend est en ligne (version {h.get('version')}, environnement {h.get('environment')}) et {db}.",
            ["get_backend_health"],
        )

    if intent == "metrics":
        m, err = _call(sources, "get_metrics")
        if err:
            return unavailable.format("Prometheus"), ["get_metrics"]
        p95 = m.get("latency_p95_seconds")
        rps = m.get("requests_per_second")
        err = m.get("error_rate_5xx")
        if err is None and rps is not None:
            err = 0.0  # du trafic mais aucune série 5xx : aucune erreur serveur
        return (
            "Sur les 5 dernières minutes :\n"
            f"• Trafic : {'pas de données' if rps is None else f'{rps:.2f} requêtes/s'}\n"
            f"• Latence p95 : {'pas de données' if p95 is None else f'{p95 * 1000:.0f} ms'}\n"
            f"• Taux d'erreurs 5xx : {_fmt_pct(err)}\n"
            f"• Erreurs client 4xx : {m.get('client_errors_4xx_per_second') or 0:.2f} /s",
            ["get_metrics"],
        )

    if intent == "alerts":
        alerts, err = _call(sources, "get_active_alerts")
        if err:
            return unavailable.format("Prometheus"), ["get_active_alerts"]
        if not alerts:
            return "✅ Aucune alerte active : rien de suspect détecté.", ["get_active_alerts"]
        body = "\n".join(f"• {a['name']} ({a['state']}, {a['severity']}) : {a['summary']}" for a in alerts)
        return f"{len(alerts)} alerte(s) active(s) :\n{body}", ["get_active_alerts"]

    return HELP, []
