from __future__ import annotations

import os
import base64
import hashlib
import json
import subprocess
import tempfile
import threading
import textwrap
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from xs_studio_mcp.config import ServerConfig
from xs_studio_mcp.constants import SCRIPT_ERROR_MARKER, SCRIPT_SUCCESS_MARKER


_AGENT_READY_MAX_AGE_SECONDS = 15
_AGENT_POLL_SECONDS = 0.2
_AGENT_VERSION = "2"
_AGENT_LOCK = threading.Lock()


@dataclass(slots=True)
class ScriptExecutionResult:
    success: bool
    return_code: int | None
    stdout: str
    output: str


def execute_xs_script(
    script_content: str,
    config: ServerConfig,
    timeout_seconds: int = 120,
) -> ScriptExecutionResult:
    if _should_reuse_window():
        return _execute_xs_script_with_agent(script_content, config, timeout_seconds)

    temp_path: Path | None = None
    output_path: Path | None = None
    try:
        output_handle, output_name = tempfile.mkstemp(suffix=".log")
        os.close(output_handle)
        output_path = Path(output_name)
        output_path.unlink(missing_ok=True)

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".py",
            delete=False,
            newline="\n",
        ) as handle:
            handle.write(_wrap_script_with_output_capture(script_content, output_path))
            temp_path = Path(handle.name)

        env = os.environ.copy()
        codesys_dir = str(config.codesys_path.parent)
        env["PATH"] = f"{codesys_dir};{env.get('PATH', '')}"

        command = _build_xs_command(config, temp_path, no_ui=_should_run_no_ui())
        completed = _run_command(
            command,
            cwd=codesys_dir,
            env=env,
            timeout_seconds=timeout_seconds,
            output_path=output_path,
        )
        output = _merge_output(
            _read_text_if_exists(output_path),
            completed.stdout or "",
        )
        if not output.strip():
            output = (
                "SCRIPT_ERROR: XS Studio returned no script output. "
                "The script may not have executed; verify --runscript support and elevation.\n"
                "Launched command: %s" % _format_command(command)
            )
        elif SCRIPT_SUCCESS_MARKER not in output and SCRIPT_ERROR_MARKER not in output:
            output = (
                output.rstrip()
                + "\nSCRIPT_ERROR: XS Studio did not report script completion.\n"
                + "Launched command: %s" % _format_command(command)
            )
        success = _calculate_success(output=output, return_code=completed.returncode)
        return ScriptExecutionResult(
            success=success,
            return_code=completed.returncode,
            stdout=output,
            output=output,
        )
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") + "\nSCRIPT_ERROR: XS Studio script timed out."
        return ScriptExecutionResult(
            success=False,
            return_code=None,
            stdout=output,
            output=output,
        )
    except OSError as exc:
        if getattr(exc, "winerror", None) == 740:
            output = (
                "SCRIPT_ERROR: XS Studio requires elevation (WinError 740). "
                "Run the MCP host/terminal as Administrator, then retry the tool call."
            )
        else:
            output = "SCRIPT_ERROR: Failed to start XS Studio: %s" % exc
        return ScriptExecutionResult(
            success=False,
            return_code=None,
            stdout=output,
            output=output,
        )
    finally:
        _unlink_if_possible(temp_path)
        _unlink_if_possible(output_path)


def _execute_xs_script_with_agent(
    script_content: str,
    config: ServerConfig,
    timeout_seconds: int,
) -> ScriptExecutionResult:
    try:
        agent_dir = _agent_dir(config)
        _ensure_agent_running(config, agent_dir, timeout_seconds=min(timeout_seconds, 90))
        request_id = uuid.uuid4().hex
        request_dir = agent_dir / "requests"
        response_dir = agent_dir / "responses"
        request_dir.mkdir(parents=True, exist_ok=True)
        response_dir.mkdir(parents=True, exist_ok=True)
        response_path = response_dir / f"{request_id}.json"
        request_path = request_dir / f"{request_id}.json"
        request_tmp_path = request_dir / f"{request_id}.tmp"

        payload = {
            "id": request_id,
            "script": base64.b64encode(script_content.encode("utf-8")).decode("ascii"),
        }
        request_tmp_path.write_text(json.dumps(payload), encoding="utf-8")
        request_tmp_path.replace(request_path)

        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            if response_path.exists():
                response = json.loads(response_path.read_text(encoding="utf-8"))
                output = base64.b64decode(response.get("output", "")).decode("utf-8", errors="replace")
                return_code = response.get("return_code")
                _unlink_if_possible(response_path)
                success = _calculate_success(output=output, return_code=return_code)
                return ScriptExecutionResult(
                    success=success,
                    return_code=return_code,
                    stdout=output,
                    output=output,
                )
            time.sleep(0.25)

        output = "SCRIPT_ERROR: XS Studio reusable agent request timed out."
        return ScriptExecutionResult(False, None, output, output)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 740:
            output = (
                "SCRIPT_ERROR: XS Studio reusable agent requires elevation (WinError 740). "
                "Run the MCP host/terminal as Administrator, then retry the tool call."
            )
        else:
            output = "SCRIPT_ERROR: Failed to use XS Studio reusable agent: %s" % exc
        return ScriptExecutionResult(False, None, output, output)
    except Exception as exc:
        output = "SCRIPT_ERROR: Failed to use XS Studio reusable agent: %s" % exc
        return ScriptExecutionResult(False, None, output, output)


def _should_reuse_window() -> bool:
    value = os.getenv("XS_STUDIO_REUSE_WINDOW", "").strip().lower()
    return value in {"1", "true", "yes", "on"}


def _agent_dir(config: ServerConfig) -> Path:
    configured = os.getenv("XS_STUDIO_AGENT_DIR", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()

    identity = "%s|%s|%s" % (
        str(config.codesys_path).lower(),
        config.profile_name,
        str(config.workspace_dir).lower(),
    )
    digest = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:12]
    return Path(tempfile.gettempdir()) / "xs_studio_mcp_agent" / digest


def _ensure_agent_running(
    config: ServerConfig,
    agent_dir: Path,
    timeout_seconds: int,
) -> None:
    with _AGENT_LOCK:
        if _agent_is_ready(agent_dir):
            return

        _stop_stale_agent(agent_dir)
        _prepare_agent_dir(agent_dir)

        agent_script_path = agent_dir / "agent.py"
        agent_log_path = agent_dir / "agent_launch.log"
        agent_script_path.write_text(_render_agent_script(agent_dir), encoding="utf-8", newline="\n")
        _unlink_if_possible(agent_log_path)

        env = os.environ.copy()
        codesys_dir = str(config.codesys_path.parent)
        env["PATH"] = f"{codesys_dir};{env.get('PATH', '')}"

        command = _build_xs_command(config, agent_script_path, no_ui=False)
        try:
            log_handle = agent_log_path.open("w", encoding="utf-8", errors="replace")
            subprocess.Popen(
                command,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                cwd=codesys_dir,
                env=env,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except Exception:
            try:
                log_handle.close()
            except Exception:
                pass
            raise

        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            if _agent_is_ready(agent_dir):
                return
            error_path = agent_dir / "agent_error.txt"
            if error_path.exists():
                raise RuntimeError(_read_text_if_exists(error_path).strip())
            time.sleep(_AGENT_POLL_SECONDS)

        raise TimeoutError(
            "XS Studio reusable agent did not become ready. Log: %s" % agent_log_path
        )


def _prepare_agent_dir(agent_dir: Path) -> None:
    agent_dir.mkdir(parents=True, exist_ok=True)
    for child_name in ("requests", "responses"):
        child_dir = agent_dir / child_name
        child_dir.mkdir(parents=True, exist_ok=True)
        for path in child_dir.glob("*.json"):
            _unlink_if_possible(path)
        for path in child_dir.glob("*.tmp"):
            _unlink_if_possible(path)
    _unlink_if_possible(agent_dir / "ready.json")
    _unlink_if_possible(agent_dir / "agent_error.txt")
    _unlink_if_possible(agent_dir / "stop")


def _agent_is_ready(agent_dir: Path) -> bool:
    ready_path = agent_dir / "ready.json"
    if not ready_path.exists():
        return False
    try:
        ready = json.loads(ready_path.read_text(encoding="utf-8"))
        pid = int(ready.get("pid", 0))
        heartbeat = float(ready.get("heartbeat", 0.0))
        version = str(ready.get("version", ""))
    except Exception:
        return False
    if version != _AGENT_VERSION:
        return False
    if pid <= 0 or time.time() - heartbeat > _AGENT_READY_MAX_AGE_SECONDS:
        return False
    return _process_exists(pid)


def _stop_stale_agent(agent_dir: Path) -> None:
    ready_path = agent_dir / "ready.json"
    if not ready_path.exists():
        return
    try:
        ready = json.loads(ready_path.read_text(encoding="utf-8"))
        pid = int(ready.get("pid", 0))
    except Exception:
        pid = 0
    try:
        (agent_dir / "stop").write_text("stop", encoding="utf-8")
    except OSError:
        return
    deadline = time.monotonic() + 8
    while pid > 0 and time.monotonic() < deadline:
        if not _process_exists(pid):
            break
        time.sleep(_AGENT_POLL_SECONDS)
    if pid > 0 and _process_exists(pid):
        _terminate_pid(pid)


def _process_exists(pid: int) -> bool:
    if os.name == "nt":
        result = subprocess.run(
            ["tasklist", "/FI", "PID eq %d" % pid, "/NH"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return str(pid) in result.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _terminate_pid(pid: int) -> None:
    if pid <= 0:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        return
    try:
        os.kill(pid, 15)
    except OSError:
        pass


def _render_agent_script(agent_dir: Path) -> str:
    return _AGENT_SCRIPT_TEMPLATE % (str(agent_dir), _AGENT_VERSION)


def _calculate_success(output: str, return_code: int | None) -> bool:
    if SCRIPT_ERROR_MARKER in output:
        return False
    if SCRIPT_SUCCESS_MARKER in output:
        return return_code in (0, None)
    return return_code == 0


def _run_command(
    command: str | list[str],
    cwd: str,
    env: dict[str, str],
    timeout_seconds: int,
    output_path: Path,
) -> subprocess.CompletedProcess[str]:
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        cwd=cwd,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    deadline = time.monotonic() + timeout_seconds
    marker_seen = False

    while time.monotonic() < deadline:
        if output_path.exists():
            output = _read_text_if_exists(output_path)
            if SCRIPT_SUCCESS_MARKER in output or SCRIPT_ERROR_MARKER in output:
                marker_seen = True
                break
        if process.poll() is not None:
            break
        time.sleep(0.5)

    if not marker_seen and process.poll() is None:
        raise subprocess.TimeoutExpired(command, timeout_seconds)

    if marker_seen and process.poll() is None:
        _terminate_process(process)

    stdout = ""
    if process.poll() is not None:
        stdout, _ = process.communicate(timeout=3)

    return subprocess.CompletedProcess(
        args=command,
        returncode=None if marker_seen else process.poll(),
        stdout=stdout or "",
        stderr=None,
    )


def _terminate_process(process: subprocess.Popen[str]) -> None:
    try:
        process.terminate()
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)
    except OSError:
        pass


def _should_run_no_ui() -> bool:
    value = os.getenv("XS_STUDIO_RUN_WITH_UI", "").strip().lower()
    return value not in {"1", "true", "yes", "on"}


def _build_xs_command(config: ServerConfig, script_path: Path, no_ui: bool = True) -> str:
    profile_name = config.profile_name.replace('"', "")
    parts = [
        _quote_command_part(str(config.codesys_path)),
        f'--profile="{profile_name}"',
    ]
    if no_ui:
        parts.append("--noUI")
    parts.append(f'--runscript="{script_path}"')
    return " ".join(parts)


def _quote_command_part(value: str) -> str:
    return subprocess.list2cmdline([value])


def _wrap_script_with_output_capture(script_content: str, output_path: Path) -> str:
    indented_script = textwrap.indent(script_content, "    ")
    return (
        "# -*- coding: utf-8 -*-\n"
        "import atexit as _xs_mcp_atexit\n"
        "import codecs as _xs_mcp_codecs\n"
        "import sys as _xs_mcp_sys\n"
        "_xs_mcp_output_handle = _xs_mcp_codecs.open(r'''%s''', 'w', 'utf-8')\n"
        "class _XsMcpFlushWriter(object):\n"
        "    def __init__(self, handle):\n"
        "        self.handle = handle\n"
        "    def write(self, data):\n"
        "        self.handle.write(data)\n"
        "        self.handle.flush()\n"
        "    def flush(self):\n"
        "        self.handle.flush()\n"
        "_xs_mcp_output_writer = _XsMcpFlushWriter(_xs_mcp_output_handle)\n"
        "_xs_mcp_sys.stdout = _xs_mcp_output_writer\n"
        "_xs_mcp_sys.stderr = _xs_mcp_output_writer\n"
        "def _xs_mcp_flush_output():\n"
        "    try:\n"
        "        _xs_mcp_output_handle.flush()\n"
        "    except Exception:\n"
        "        pass\n"
        "_xs_mcp_atexit.register(_xs_mcp_flush_output)\n\n"
        "try:\n"
        "%s\n"
        "finally:\n"
        "    _xs_mcp_flush_output()\n"
        "    try:\n"
        "        system.exit()\n"
        "    except Exception:\n"
        "        pass\n"
    ) % (str(output_path), indented_script)


def _read_text_if_exists(path: Path | None) -> str:
    if path is None or not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _unlink_if_possible(path: Path | None) -> None:
    if path is None or not path.exists():
        return
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def _merge_output(script_output: str, process_output: str) -> str:
    parts = [part for part in (script_output, process_output) if part.strip()]
    return "\n".join(parts)


def _format_command(command: str | list[str]) -> str:
    if isinstance(command, str):
        return command
    return subprocess.list2cmdline(command)


_AGENT_SCRIPT_TEMPLATE = r"""# -*- coding: utf-8 -*-
import base64
import codecs
import json
import os
import sys
import time
import traceback

AGENT_DIR = r'''%s'''
AGENT_VERSION = '%s'
REQUEST_DIR = os.path.join(AGENT_DIR, 'requests')
RESPONSE_DIR = os.path.join(AGENT_DIR, 'responses')
READY_PATH = os.path.join(AGENT_DIR, 'ready.json')
ERROR_PATH = os.path.join(AGENT_DIR, 'agent_error.txt')
STOP_PATH = os.path.join(AGENT_DIR, 'stop')


class _XsMcpExit(BaseException):
    def __init__(self, code=0):
        self.code = code


class _XsMcpCaptureWriter(object):
    def __init__(self):
        self.parts = []

    def write(self, data):
        try:
            if isinstance(data, unicode):
                self.parts.append(data)
            else:
                self.parts.append(data.decode('utf-8', 'replace'))
        except NameError:
            self.parts.append(str(data))

    def flush(self):
        pass

    def getvalue(self):
        return ''.join(self.parts)


def _ensure_dirs():
    for path in (AGENT_DIR, REQUEST_DIR, RESPONSE_DIR):
        if not os.path.isdir(path):
            os.makedirs(path)


def _write_text(path, text):
    handle = codecs.open(path, 'w', 'utf-8')
    try:
        handle.write(text)
    finally:
        handle.close()


def _write_json_atomic(path, data):
    tmp_path = path + '.tmp'
    _write_text(tmp_path, json.dumps(data))
    if os.path.exists(path):
        os.remove(path)
    os.rename(tmp_path, path)


def _heartbeat():
    _write_json_atomic(READY_PATH, {
        'pid': os.getpid(),
        'heartbeat': time.time(),
        'version': AGENT_VERSION,
        'status': 'ready',
    })


def _encode_output(output):
    try:
        raw = output.encode('utf-8')
    except Exception:
        raw = str(output)
    encoded = base64.b64encode(raw)
    if not isinstance(encoded, str):
        encoded = encoded.decode('ascii')
    return encoded


def _decode_script(encoded_script):
    raw = base64.b64decode(encoded_script)
    try:
        return raw.decode('utf-8')
    except AttributeError:
        return raw


def _fake_exit(code=0):
    raise _XsMcpExit(code)


def _execute_request(request):
    capture = _XsMcpCaptureWriter()
    original_stdout = sys.stdout
    original_stderr = sys.stderr
    original_exit = sys.exit
    return_code = 0
    try:
        sys.stdout = capture
        sys.stderr = capture
        sys.exit = _fake_exit
        script = _decode_script(request.get('script', ''))
        exec_globals = {
            '__name__': '__xs_studio_mcp_request__',
            '__file__': '<xs-studio-mcp-agent-request>',
        }
        try:
            exec compile(script, '<xs-studio-mcp-agent-request>', 'exec') in exec_globals, exec_globals
        except _XsMcpExit as exc:
            try:
                return_code = int(exc.code or 0)
            except Exception:
                return_code = 1
        except Exception:
            return_code = 1
            traceback.print_exc()
            print('SCRIPT_ERROR: Unhandled request exception.')
    finally:
        sys.stdout = original_stdout
        sys.stderr = original_stderr
        sys.exit = original_exit
    return {
        'id': request.get('id'),
        'return_code': return_code,
        'output': _encode_output(capture.getvalue()),
    }


def _load_request(path):
    handle = codecs.open(path, 'r', 'utf-8')
    try:
        return json.loads(handle.read())
    finally:
        handle.close()


def _serve_forever():
    _ensure_dirs()
    _heartbeat()
    while not os.path.exists(STOP_PATH):
        _heartbeat()
        for name in sorted(os.listdir(REQUEST_DIR)):
            if not name.endswith('.json'):
                continue
            request_path = os.path.join(REQUEST_DIR, name)
            try:
                request = _load_request(request_path)
                response = _execute_request(request)
                request_id = request.get('id') or name[:-5]
                response_path = os.path.join(RESPONSE_DIR, request_id + '.json')
                _write_json_atomic(response_path, response)
            except Exception:
                fallback_id = name[:-5]
                response_path = os.path.join(RESPONSE_DIR, fallback_id + '.json')
                capture = traceback.format_exc() + '\nSCRIPT_ERROR: Agent failed to execute request.'
                _write_json_atomic(response_path, {
                    'id': fallback_id,
                    'return_code': 1,
                    'output': _encode_output(capture),
                })
            try:
                os.remove(request_path)
            except Exception:
                pass
        time.sleep(0.2)


try:
    _serve_forever()
except Exception:
    _write_text(ERROR_PATH, traceback.format_exc())
"""
