import requests

import main
from lib.utils import search_web


class Response:
    def __init__(self, status_code, data=None):
        self.status_code, self.data = status_code, data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


def test_search_web_queries_searxng(monkeypatch, no_env_leak, isolated_cwd):
    seen = {}

    def fake_get(url, params=None, timeout=None):
        seen.update(url=url, **params)
        return Response(200, {"results": [{"title": "T", "url": "https://e.test", "content": "C"}]})

    monkeypatch.setattr(requests, "get", fake_get)
    assert search_web("sqlite") == "T\nhttps://e.test\nC"
    assert seen == {"url": "http://ai-searxng:8080/search", "q": "sqlite", "format": "json"}


def test_search_web_explains_disabled_json(monkeypatch, no_env_leak, isolated_cwd):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Response(403))
    assert "search.formats" in search_web("x")


def test_only_one_discord_tool_is_registered():
    from ai_io import discord, webhook
    assert len(discord.register()["tools"]) == 1
    assert webhook.register()["tools"] == []


def test_custom_tools_have_docstrings():
    # CrewAI refuses to build a tool from a function without one
    from tools.file_write_safe import file_write_safe
    from tools.terminal_safe import safe_terminal_exec
    assert file_write_safe.__doc__ and safe_terminal_exec.__doc__
