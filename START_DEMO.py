

import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser


# __file__ makes the script independent of the folder it was launched from.
PROJECT_ROOT = Path(__file__).resolve().parent
API_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "http://127.0.0.1:5173"

# Generous limits allow model warmup and document indexing on a laptop.
# These are seconds; increase them here if this laptop needs more time.
COMPOSE_TIMEOUT = 15 * 60
BACKEND_TIMEOUT = 10 * 60
INGEST_TIMEOUT = 30 * 60
RETRIEVAL_TIMEOUT = 10 * 60
FRONTEND_TIMEOUT = 90
POLL_INTERVAL = 3
REQUEST_TIMEOUT = 5


class DemoError(Exception):
    """A short, actionable message that can be shown without a traceback."""


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Keep authenticated requests on the local API, even if it redirects.
        return None


# Local traffic should bypass system proxies. Never log request headers or
# response bodies: either could contain private information.
HTTP = urllib.request.build_opener(
    urllib.request.ProxyHandler({}), NoRedirects()
)


def run_command(command, timeout, failure_message):
    """Run a command in the project root without showing sensitive output."""
    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise DemoError(
            failure_message + " It took too long; check Docker Desktop and try again."
        ) from None
    except OSError:
        raise DemoError(failure_message) from None
    if result.returncode != 0:
        # Docker may echo .env contents in an error; do not print its output.
        raise DemoError(failure_message)


def start_backend():
    docker = shutil.which("docker")
    if docker is None:
        raise DemoError(
            "Docker was not found. Install Docker Desktop, then reopen this window."
        )
    run_command([docker, "--version"], 15, "Docker could not run. Check Docker Desktop.")
    run_command(
        [docker, "compose", "version"], 15,
        "Docker Compose was not found. Check your Docker Desktop installation.",
    )
    print("Starting Docker services (model warmup may take a few minutes)...", flush=True)
    run_command(
        [docker, "compose", "up", "-d"], COMPOSE_TIMEOUT,
        "Docker could not start the project. Open Docker Desktop, wait until it "
        "is running, and try again. If it still fails, check this project's "
        "containers in Docker Desktop.",
    )


def get_health(timeout=REQUEST_TIMEOUT):
    """A reachable API is not enough: inspect the actual readiness fields."""
    request = urllib.request.Request(API_URL + "/health", headers={"Accept": "application/json"})
    try:
        with HTTP.open(request, timeout=timeout) as response:
            health = json.load(response)
        return health if isinstance(health, dict) else None
    except urllib.error.HTTPError as error:
        error.close()
        return None
    except (OSError, urllib.error.URLError, ValueError):
        # Connection failures are normal while containers are starting.
        return None


def backend_ready(health):
    return bool(
        health
        and health.get("status") == "ok"
        and health.get("api") == "ok"
        and health.get("ollama") == "ok"
        and health.get("model") == "available"
        and isinstance(health.get("retrieval_ready"), bool)
    )


def health_status(health):
    # Use our own labels instead of displaying arbitrary API response text.
    if not health or health.get("api") != "ok":
        return "The local API is still starting."
    if health.get("ollama") != "ok":
        return "Ollama is still starting."
    if health.get("model") != "available":
        return "The AI model is not ready yet."
    if health.get("retrieval_ready") is not True:
        return "The documents are not searchable yet."
    return "The API has not confirmed that all services are ready."


def wait_for_health(timeout, require_retrieval=False):
    deadline = time.monotonic() + timeout
    next_update = time.monotonic() + 30
    last_health = None
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        last_health = get_health(timeout=max(0.1, min(REQUEST_TIMEOUT, remaining)))
        if backend_ready(last_health) and (
            not require_retrieval or last_health.get("retrieval_ready") is True
        ):
            return last_health
        if time.monotonic() >= next_update:
            print("Still waiting. " + health_status(last_health), flush=True)
            next_update = time.monotonic() + 30
        time.sleep(max(0, min(POLL_INTERVAL, deadline - time.monotonic())))
    advice = (
        "Check the API container in Docker Desktop and try again."
        if require_retrieval else
        "Check the project's containers in Docker Desktop. The model may need "
        "more time to warm up or finish its first download; then try again."
    )
    raise DemoError("Waited too long. " + health_status(last_health) + " " + advice)


def read_api_key():
    """Read one literal, single-line .env value; never print or export the key."""
    try:
        # utf-8-sig also handles a .env saved with a Windows UTF-8 BOM.
        lines = (PROJECT_ROOT / ".env").read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        raise DemoError("Could not read .env. Check that it exists in the project folder.") from None

    value = None
    for line in lines:
        match = re.match(r"^\s*(?:export\s+)?RAG_API_KEY\s*=\s*(.*)$", line)
        if match:
            value = match.group(1).strip()  # Last definition wins, as in .env.
    if value is None:
        raise DemoError("RAG_API_KEY is missing from .env. Add your project's API key and try again.")
    if value.startswith("#"):
        value = ""  # A comment after an empty assignment is not an API key.

    if value.startswith(("'", '"')):
        # Accept matching quotes and an optional trailing comment.
        match = re.fullmatch(r"(['\"])(.*?)\1\s*(?:#.*)?", value)
        if match is None:
            raise DemoError("Check the quotes around RAG_API_KEY in .env.")
        value = match.group(2)
    else:
        # A # inside the value is literal; whitespace before # starts a comment.
        value = re.split(r"\s+#", value, maxsplit=1)[0].rstrip()

    if not value or any(ord(char) < 32 or ord(char) > 126 for char in value):
        raise DemoError("RAG_API_KEY in .env must be a non-empty, single-line text value.")
    # Compose expands variables in unquoted/double-quoted values. A generated
    # literal key avoids differences between Compose and this small .env reader.
    if "$" in value or "\\" in value:
        raise DemoError("Use a literal RAG_API_KEY in .env, without variable references or backslashes.")
    return value


def ingest_documents(api_key):
    documents = PROJECT_ROOT / "local_documents"
    try:
        filenames = sorted(
            (path.name for path in documents.iterdir()
             if path.is_file() and path.suffix.lower() == ".pdf"),
            key=str.casefold,
        )
    except OSError:
        raise DemoError("Could not read local_documents. Put your policy PDFs in that folder.") from None
    if not filenames:
        raise DemoError("No PDFs were found in local_documents. Add your policy PDFs and try again.")
    # The project's API accepts at most 100 files in one replacement index.
    if len(filenames) > 100:
        raise DemoError("The API accepts up to 100 PDFs. Check the files in local_documents.")

    print(f"Indexing {len(filenames)} PDFs (this can take several minutes)...", flush=True)
    # UTF-8 JSON preserves Arabic and other Unicode filenames. Send names only,
    # because Docker mounts local_documents as the API's source folder.
    payload = json.dumps({"files": filenames}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        API_URL + "/ingest",
        data=payload,
        headers={"Content-Type": "application/json", "X-API-Key": api_key},
        method="POST",
    )
    try:
        # Ingestion is synchronous: one long request, followed by a health check.
        with HTTP.open(request, timeout=INGEST_TIMEOUT) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        error.close()
        if error.code in (401, 403):
            message = "The API rejected the key. Check RAG_API_KEY in .env and restart the API container."
        elif error.code in (400, 404, 422):
            message = "The API could not load the PDFs. Check local_documents and the API container."
        else:
            message = "Document indexing failed. Check the API container in Docker Desktop and try again."
        raise DemoError(message) from None
    except (TimeoutError, socket.timeout):
        raise DemoError(
            "Document indexing took too long. It may still be running; check the API "
            "container in Docker Desktop before trying again."
        ) from None
    except (OSError, urllib.error.URLError):
        raise DemoError("Lost contact with the API while indexing PDFs. Check Docker Desktop and try again.") from None
    except ValueError:
        raise DemoError("The API returned an unreadable indexing result. Check the API container.") from None
    if not isinstance(result, dict) or result.get("status") != "completed":
        raise DemoError("The API did not confirm document indexing. Check the API container.")
    warnings = result.get("warnings")
    if isinstance(warnings, list) and warnings:
        print(f"Indexing reported {len(warnings)} warning(s). Review the API logs if answers seem incomplete.")
    return len(filenames)


def frontend_reachable(timeout=REQUEST_TIMEOUT):
    try:
        with HTTP.open(FRONTEND_URL, timeout=timeout) as response:
            return 200 <= response.status < 300
    except urllib.error.HTTPError as error:
        error.close()
        return False
    except (OSError, urllib.error.URLError):
        return False


def start_frontend():
    frontend = PROJECT_ROOT / "frontend"
    if not (frontend / "package.json").is_file():
        raise DemoError("frontend/package.json is missing. Check that this is the complete project folder.")
    if frontend_reachable():
        print("The website is already running; reusing it.")
        return
    if os.name != "nt":
        raise DemoError("Run this launcher on Windows to open the website in a separate console.")
    npm = shutil.which("npm.cmd")
    if npm is None:
        raise DemoError("npm was not found. Install Node.js, then reopen this window and try again.")
    cmd = shutil.which("cmd.exe")
    if cmd is None:
        raise DemoError("Could not open a Windows command window. Check your Windows installation.")

    print("Starting the website in a separate window...", flush=True)
    # npm.cmd needs cmd.exe on Windows. /d disables custom shell startup commands;
    # /k keeps errors visible. Outer quotes handle paths such as Program Files.
    # strictPort prevents Vite silently switching to 5174 when 5173 is occupied.
    command = f'"{cmd}" /d /s /k ""{npm}" run dev -- --port 5173 --strictPort"'
    try:
        subprocess.Popen(
            command,
            cwd=frontend,
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
    except OSError:
        raise DemoError("Could not start the website. Check Node.js and the frontend folder.") from None

    deadline = time.monotonic() + FRONTEND_TIMEOUT
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        if frontend_reachable(timeout=max(0.1, min(REQUEST_TIMEOUT, remaining))):
            return
        time.sleep(max(0, min(POLL_INTERVAL, deadline - time.monotonic())))
    raise DemoError(
        "The website did not start in time. Read the separate website window. "
        "If dependencies are missing, run npm install in frontend; "
        "if port 5173 is busy, close the app using it and try again."
    )


def main():
    print("Policy Copilot - interview startup", flush=True)
    try:
        os.chdir(PROJECT_ROOT)
        start_backend()
        print("Waiting for the API, Ollama, and AI model...", flush=True)
        health = wait_for_health(BACKEND_TIMEOUT)
        api_key = read_api_key()
        indexed_count = None
        if health["retrieval_ready"] is False:
            indexed_count = ingest_documents(api_key)
            print("Confirming the documents are searchable...", flush=True)
            wait_for_health(RETRIEVAL_TIMEOUT, require_retrieval=True)
        else:
            print("The documents are already searchable; skipping indexing.")
        del api_key  # Keep the secret out of subsequent steps and summaries.
        start_frontend()

        try:
            browser_opened = webbrowser.open(FRONTEND_URL, new=2)
        except (OSError, webbrowser.Error):
            browser_opened = False
        print("\nReady for your interview demo!")
        print("API, Ollama, model, and document search: ready.")
        if indexed_count is not None:
            print(f"PDFs indexed: {indexed_count}.")
        print("Website: " + FRONTEND_URL)
        if not browser_opened:
            print("Open the website link above in your browser.")
        print("Keep Docker Desktop and the website's console open during the demo.")
        return 0
    except DemoError as error:
        print("\nStartup stopped: " + str(error), file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        print("\nStartup cancelled. Services already started may still be running.", flush=True)
        return 130
    except Exception:
        # Do not expose secrets via a raw exception or an interview-day traceback.
        print(
            "\nStartup stopped: An unexpected problem occurred. Check Docker Desktop "
            "and the website window, then try again.", file=sys.stderr, flush=True,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
