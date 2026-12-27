import os
import json
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import requests

# Cache path locations relative to standard execution directories
CONFIG_FILE_PATH = Path("config.json")


def get_config_value(key: str, default: Any = None) -> Any:
    """
    Centralized configuration manager.
    Priority 1: config.json (checked dynamically to allow on-the-fly updates)
    Priority 2: system environment / .env wrapper variables via os.getenv
    Priority 3: local default parameter fallback value
    """
    # Priority 1: Check inside config.json if the file physically exists on host
    if CONFIG_FILE_PATH.exists():
        try:
            with open(CONFIG_FILE_PATH, "r") as f:
                config_data = json.load(f)
                # Safely return value if key exists and is not explicitly null
                if config_data and key in config_data and config_data[key] is not None:
                    return config_data[key]
        except (json.JSONDecodeError, IOError):
            # Gracefully ignore malformed json states during live writing changes
            pass

    # Priority 2: Fallback to reading the system environment
    # This is the ONLY legal place in the application where os.getenv is executed
    env_value = os.getenv(key)
    if env_value is not None:
        return env_value

    # Priority 3: Fallback to the default parameter value
    return default


def update_heartbeat():
    """Writes a literal UNIX timestamp to the health-check heart monitor file."""
    import time

    try:
        with open("/tmp/heartbeat", "w") as f:
            f.write(str(int(time.time())))
    except IOError:
        pass


@contextmanager
def heartbeat_while_running(max_seconds: int, interval: float = 30):
    """
    Keeps the heartbeat fresh while a long blocking call runs.

    Beating stops after `max_seconds`, so a call that hangs past the mission
    timeout still turns the container unhealthy and gets it restarted.
    """
    done = threading.Event()
    deadline = time.monotonic() + max_seconds

    def beat():
        while time.monotonic() < deadline:
            update_heartbeat()
            if done.wait(interval):
                return

    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def set_mission_timeout(seconds: int):
    """Sets a hard execution limit timer baseline on the system runtime process."""
    import signal

    def timeout_handler(signum, frame):
        raise TimeoutError(
            "🚨 Critical Failure: System mission execution hard limit timed out."
        )

    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(seconds)


def clear_mission_timeout():
    """Clears the active execution limit timer baseline safely."""
    import signal

    signal.alarm(0)


def get_active_plugins() -> dict:
    """Safely retrieves active JSON/legacy system feature toggles."""
    plugins_file = Path("plugins/plugins.json")
    if plugins_file.exists():
        try:
            with open(plugins_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def ensure_sandbox_dir(safe_dir: str):
    """
    Ensures a sandbox workspace directory exists on disk, creating it if
    missing. Shared by tools that need a writable sandbox root (file writes,
    terminal execution) so the create-and-report-failure logic lives in one
    place instead of being duplicated across each tool module.

    Returns None on success, or a formatted error string on failure - the
    caller is expected to return that string directly to short-circuit.
    """
    if not os.path.exists(safe_dir):
        try:
            os.makedirs(safe_dir)
        except Exception as e:
            return f"❌ System Error: Failed to initialize sandbox workspace path: {str(e)}"
    return None


def split_message(message: str, limit: int = 2000) -> list:
    """Splits text into chunks of at most `limit` characters, preferring line breaks."""
    chunks = []
    while len(message) > limit:
        cut = message.rfind("\n", 0, limit + 1)
        if cut <= 0:
            cut = message.rfind(" ", 0, limit + 1)
        if cut <= 0:
            cut = limit
        chunks.append(message[:cut])
        message = message[cut:].lstrip("\n ")
    if message or not chunks:
        chunks.append(message)
    return chunks


def post_discord_message(url: str, headers: dict, message: str) -> bool:
    """Posts a message in as many parts as Discord needs, honoring its rate limit."""
    for chunk in split_message(message):
        for attempt in range(3):
            res = requests.post(url, headers=headers, json={"content": chunk}, timeout=10)
            if res.status_code != 429 or attempt == 2:
                break
            time.sleep(min(float(res.json().get("retry_after", 1)), 30))
        if res.status_code not in [200, 201]:
            return False
    return True


def search_web(query: str, max_results: int = 8) -> str:
    """Searches through the local SearXNG instance and returns a short text digest."""
    base = get_config_value("SEARXNG_URL", "http://ai-searxng:8080").rstrip("/")
    try:
        res = requests.get(f"{base}/search", params={"q": query, "format": "json"}, timeout=20)
        if res.status_code == 403:
            return "❌ Search failed: enable 'json' under search.formats in SearXNG's settings.yml."
        res.raise_for_status()
        results = res.json().get("results", [])[:max_results]
    except Exception as e:
        return f"❌ Search failed: {e}"
    if not results:
        return "No search results found."
    return "\n\n".join(
        f"{r.get('title', '')}\n{r.get('url', '')}\n{r.get('content', '')}" for r in results
    )
