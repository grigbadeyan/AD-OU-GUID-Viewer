"""Hidden PowerShell runner.

Scripts run with the current Windows session token (Kerberos), no window,
passed via -EncodedCommand. Every script prints one line: OK:<json> or ERR:<message>.
"""
import base64
import json
import subprocess

from ..config import PS_TIMEOUT

PRELUDE = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
try {
    Import-Module ActiveDirectory -ErrorAction Stop
    $sp = @{}
    $srv = __SERVER__
    if ($srv) { $sp.Server = $srv }
__BODY__
} catch {
    'ERR:' + $_.Exception.Message
}
"""


def ps_str(s: str) -> str:
    """Single-quoted PowerShell string literal."""
    return "'" + s.replace("'", "''") + "'"


def build_script(body: str, server: str = "") -> str:
    """Wrap a body with module import, error handling and @sp (-Server) splat."""
    return PRELUDE.replace("__SERVER__", ps_str(server) if server else "''").replace("__BODY__", body)


def run_ps(script: str) -> str:
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0  # SW_HIDE
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
         "-WindowStyle", "Hidden", "-EncodedCommand", encoded],
        capture_output=True, startupinfo=si,
        creationflags=subprocess.CREATE_NO_WINDOW, timeout=PS_TIMEOUT,
    )
    out = proc.stdout.decode("utf-8", errors="replace").strip()
    if not out:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        out = "ERR:" + (err or "No output from PowerShell")
    return out


def parse_output(out: str):
    """Return (ok, data_or_error_message)."""
    line = next((l for l in out.splitlines() if l.startswith(("OK:", "ERR:"))), None)
    if line is None:
        return False, out
    if line.startswith("ERR:"):
        return False, line[4:]
    try:
        return True, json.loads(line[3:] or "null")
    except ValueError as ex:
        return False, f"Bad response from PowerShell: {ex}"


def execute(body: str, server: str = ""):
    """Build, run and parse. Returns (ok, data_or_error)."""
    try:
        return parse_output(run_ps(build_script(body, server)))
    except Exception as ex:  # timeout, powershell missing, ...
        return False, str(ex)
