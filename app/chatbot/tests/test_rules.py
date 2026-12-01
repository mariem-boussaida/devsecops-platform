import pytest

from app import rules


@pytest.mark.parametrize("message,intent", [
    ("Combien de tâches reste-t-il ?", "stats"),
    ("9adech men task ?", "stats"),
    ("Quelles sont les tâches urgentes ?", "list"),
    ("Le backend est-il en bonne santé ?", "health"),
    ("Quelle est la latence de l'API ?", "metrics"),
    ("Y a-t-il des alertes de sécurité ?", "alerts"),
    ("Bonjour", "help"),
    ("Raconte une blague", "help"),
])
def test_detect_intent(message, intent):
    assert rules.detect_intent(message) == intent


def test_task_filters():
    assert rules.task_filters("tâches urgentes pas encore terminées") == {"priority": "high", "done": False}
    assert rules.task_filters("liste des tâches terminées") == {"done": True}
    assert rules.task_filters("liste") == {}


def test_answer_stats(sources):
    text, used = rules.answer("Combien de tâches ?", sources)
    assert "4 tâches" in text and "50.0 %" in text
    assert "Corriger les CVE Starlette" in text
    assert used == ["get_task_stats"]


def test_answer_list_filtered(sources):
    text, _ = rules.answer("Quelles tâches urgentes restent à faire ?", sources)
    assert "1 tâche(s)" in text and "#2" in text and "#1 " not in text


def test_answer_list_empty(sources):
    text, _ = rules.answer("Liste les tâches basse priorité restantes", sources)
    assert text == "Aucune tâche ne correspond à cette demande."


def test_answer_health(sources):
    text, _ = rules.answer("Est-ce que le backend marche ?", sources)
    assert "en ligne" in text and "base de données répond" in text


def test_answer_metrics(sources):
    text, _ = rules.answer("Quelle est la latence ?", sources)
    assert "120 ms" in text and "2.50 requêtes/s" in text and "1.0 %" in text


def test_answer_alerts(sources):
    text, _ = rules.answer("Y a-t-il une attaque ?", sources)
    assert "SuspiciousClientErrors" in text


def test_answer_help(sources):
    text, used = rules.answer("Bonjour", sources)
    assert text == rules.HELP and used == []


def test_services_down(down_sources):
    assert "injoignable" in rules.answer("Combien de tâches ?", down_sources)[0]
    assert "injoignable" in rules.answer("Quelles tâches ?", down_sources)[0]
    assert "injoignable" in rules.answer("latence ?", down_sources)[0]
    assert "injoignable" in rules.answer("alertes ?", down_sources)[0]
    assert "ne répond pas" in rules.answer("santé du backend ?", down_sources)[0]


def test_answer_metrics_without_5xx_series(sources, monkeypatch):
    monkeypatch.setattr(sources, "metrics", lambda: {"requests_per_second": 1.0, "error_rate_5xx": None})
    text, _ = rules.answer("latence ?", sources)
    assert "5xx : 0.0 %" in text and "Latence p95 : pas de données" in text
