"""Tests de la boucle agentique avec un faux client Anthropic (aucun appel réseau)."""
import json
from types import SimpleNamespace

import anthropic
import httpx

from app.agent import ChatAgent
from app.config import get_settings
from app.schemas import ChatRequest
from app.tools import execute_tool


def text_block(text):
    return SimpleNamespace(type="text", text=text)


def tool_block(name, args, id_="toolu_1"):
    return SimpleNamespace(type="tool_use", name=name, input=args, id=id_)


def response(stop_reason, *blocks):
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocks))


class FakeClient:
    """Imite client.beta.messages.create et enregistre les requêtes."""

    def __init__(self, responses=None, error=None):
        self.responses = list(responses or [])
        self.error = error
        self.calls = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(json.loads(json.dumps(kwargs, default=lambda o: o.__dict__)))
        if self.error:
            raise self.error
        return self.responses.pop(0)


def test_agent_calls_tool_then_answers(sources):
    fake = FakeClient([
        response("tool_use", tool_block("get_task_stats", {})),
        response("end_turn", text_block("Il reste 2 tâches, dont 1 urgente.")),
    ])
    agent = ChatAgent(get_settings(), sources, client=fake)
    out = agent.answer(ChatRequest(message="Où en est le projet ?"))

    assert out.mode == "llm"
    assert out.answer == "Il reste 2 tâches, dont 1 urgente."
    assert out.sources == ["get_task_stats"]
    # 2e appel : le résultat de l'outil a bien été renvoyé à Claude
    tool_result = fake.calls[1]["messages"][-1]["content"][0]
    assert tool_result["type"] == "tool_result" and tool_result["is_error"] is False
    assert json.loads(tool_result["content"])["todo"] == 2
    assert fake.calls[0]["model"] == "claude-opus-5-5"
    assert fake.calls[0]["fallbacks"] == "default"


def test_agent_keeps_history(sources):
    fake = FakeClient([response("end_turn", text_block("ok"))])
    agent = ChatAgent(get_settings(), sources, client=fake)
    agent.answer(ChatRequest(message="et celles en haute priorité ?", history=[
        {"role": "assistant", "content": "Bonjour !"},
        {"role": "user", "content": "combien de tâches ?"},
        {"role": "assistant", "content": "4 tâches."},
    ]))
    msgs = fake.calls[0]["messages"]
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]
    assert msgs[-1]["content"] == "et celles en haute priorité ?"


def test_agent_falls_back_to_rules_on_api_error(sources):
    err = anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))
    agent = ChatAgent(get_settings(), sources, client=FakeClient(error=err))
    out = agent.answer(ChatRequest(message="Combien de tâches ?"))
    assert out.mode == "rules" and "4 tâches" in out.answer


def test_agent_refusal(sources):
    agent = ChatAgent(get_settings(), sources, client=FakeClient([response("refusal")]))
    assert agent.answer(ChatRequest(message="...")).answer == "Je ne peux pas répondre à cette demande."


def test_agent_stops_after_max_rounds(sources):
    loop = [response("tool_use", tool_block("get_metrics", {}, f"t{i}")) for i in range(10)]
    agent = ChatAgent(get_settings(), sources, client=FakeClient(loop))
    out = agent.answer(ChatRequest(message="latence ?"))
    assert "trop d'étapes" in out.answer and out.sources == ["get_metrics"]


def test_unknown_tool_is_rejected(sources):
    content, is_error = execute_tool(sources, "delete_all_tasks", {})
    assert is_error and "inconnu" in content


def test_tool_arguments_are_sanitized(sources):
    content, is_error = execute_tool(sources, "list_tasks", {"priority": "'; DROP TABLE tasks;--", "done": "yes"})
    assert not is_error and len(json.loads(content)) == 4  # filtres invalides ignorés


def test_tool_errors_are_reported(down_sources):
    content, is_error = execute_tool(down_sources, "get_metrics", {})
    assert is_error and "indisponible" in content


def test_llm_disabled_without_key(sources):
    assert ChatAgent(get_settings(), sources).mode == "rules"
