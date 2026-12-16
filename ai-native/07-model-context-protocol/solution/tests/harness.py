import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "2026-07-28"
META = {
    "io.modelcontextprotocol/protocolVersion": VERSION,
    "io.modelcontextprotocol/clientInfo": {"name": "test-client", "version": "0.1"},
    "io.modelcontextprotocol/clientCapabilities": {},
}


def modern_params(params=None):
    return {**(params or {}), "_meta": dict(META)}


class ServerProcess:
    def __init__(self, notes=None):
        self.notes_dir = tempfile.mkdtemp(prefix="mcp-notes-")
        for name, text in (notes or {}).items():
            with open(os.path.join(self.notes_dir, name), "w", encoding="utf-8") as handle:
                handle.write(text)
        self.process = subprocess.Popen(
            [sys.executable, "-B", "-m", "mcpserver", "--notes-dir", self.notes_dir],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self.lines = queue.Queue()
        self.stdout_lines = []
        threading.Thread(target=self._pump, daemon=True).start()
        self._next_id = 0

    def _pump(self):
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def send_raw(self, text):
        self.process.stdin.write(text)
        self.process.stdin.flush()

    def read_line(self, timeout=5):
        line = self.lines.get(timeout=timeout)
        if line is not None:
            self.stdout_lines.append(line)
        return line

    def read_message(self, timeout=5):
        return json.loads(self.read_line(timeout))

    def request(self, method, params=None, modern=True):
        self._next_id += 1
        body = modern_params(params) if modern else (params or {})
        message = {"jsonrpc": "2.0", "id": self._next_id, "method": method, "params": body}
        self.send_raw(json.dumps(message) + "\n")
        return self.read_message()

    def notify(self, method, params=None):
        self.send_raw(json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}}) + "\n")

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.process.stdout.close()
        self.process.stderr.close()
        shutil.rmtree(self.notes_dir, ignore_errors=True)
