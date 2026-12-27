import os
import shlex
import re
import subprocess
from ai_layer.orchestrator import tool
from lib.utils import get_config_value, ensure_sandbox_dir


SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)


@tool("safe_terminal_exec")
def safe_terminal_exec(command: str) -> str:
    """Runs a python or pytest command inside the output directory and returns what it printed."""
    # Centralized Configurations: Pull workspace and timeout properties
    safe_dir = get_config_value("SAFE_OUTPUT_DIR", "/app/output")
    exec_timeout = int(get_config_value("TOOL_EXEC_TIMEOUT", 30))

    # Security Check: Only allow clean, verified execution commands
    try:
        args = shlex.split(command)
    except ValueError as e:
        return f"❌ Execution Failed: could not parse the command: {e}"
    if len(args) < 2 or args[0] not in ("python", "python3", "pytest"):
        return "❌ Security Violation: Only 'python' and 'pytest' execution patterns are permitted."

    # Security Check: Prevent path traversal breakouts inside tool args
    if ".." in command:
        return "❌ Security Violation: Path traversal operations inside command definitions are forbidden."

    sandbox_error = ensure_sandbox_dir(safe_dir)
    if sandbox_error:
        return sandbox_error

    try:
        # Run the validation script strictly using the dynamic safe_dir as the working directory root
        # No shell, so ";", "|" and "&&" are passed along as plain arguments
        env = {k: v for k, v in os.environ.items() if not SECRET_NAME.search(k)}
        result = subprocess.run(
            args,
            env=env,
            cwd=safe_dir,
            capture_output=True,
            text=True,
            timeout=exec_timeout,
        )
        output = result.stdout if result.stdout else ""
        errors = result.stderr if result.stderr else ""
        return f"--- Sandbox Execution Output ---\n{output}\n--- Errors/Warnings ---\n{errors}"
    except subprocess.TimeoutExpired:
        return f"❌ Execution Failed: Command execution timed out after {exec_timeout} seconds."
    except Exception as e:
        return f"❌ Execution Failed: Shell system loop error: {str(e)}"


def get_tools():
    return [safe_terminal_exec]
