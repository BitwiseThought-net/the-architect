import json

import requests

import main
from lib.utils import split_message


def test_split_message_respects_limit_and_prefers_line_breaks():
    assert split_message("short") == ["short"]
    assert split_message("aaaa\nbbbb", limit=6) == ["aaaa", "bbbb"]
    chunks = split_message("x" * 4500)
    assert [len(c) for c in chunks] == [2000, 2000, 500]


def test_long_discord_message_is_sent_in_parts_and_retries_rate_limit(monkeypatch):
    from ai_io import discord

    sent, statuses = [], [429, 200, 200, 200]

    class Response:
        def __init__(self, code):
            self.status_code = code

        def json(self):
            return {"retry_after": 0}

    def fake_post(url, headers=None, json=None, timeout=None):
        sent.append(json["content"])
        return Response(statuses.pop(0))

    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.setattr(discord, "SETTINGS", {"BOT_TOKEN": "t", "SERVER_ID": "s", "CHANNEL_ID": "c"})
    assert discord.broadcast_status("y" * 4500) is True
    assert [len(c) for c in sent] == [2000, 2000, 2000, 500]


def test_invalid_ledger_template_still_saves_the_result(isolated_cwd, no_env_leak):
    main.persist_agent_knowledge("a", "crewai", 1, "d", "KEEP-ME", '{ "agent": "{agent_name}" }')
    (ledger,) = (isolated_cwd / "knowledge").iterdir()
    assert "KEEP-ME" in ledger.read_text()


def test_example_ledger_template_renders(isolated_cwd, no_env_leak):
    from pathlib import Path
    example = Path(main.__file__).with_name("config.json.example")
    template = json.loads(example.read_text())["ledger_template"]
    main.persist_agent_knowledge("a", "crewai", 1, "d", "r", template)
    (ledger,) = (isolated_cwd / "knowledge").iterdir()
    assert json.loads(ledger.read_text()) == {"agent": "a", "actions_logged": "r"}
