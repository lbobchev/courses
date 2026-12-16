import json
import os
import signal
import subprocess
import sys
import threading
import unittest

import http.client

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def start(extra_env):
    env = {k: v for k, v in os.environ.items() if not k.startswith("APP_")}
    env.update(extra_env)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.Popen(
        [sys.executable, "-m", "app"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


class ProcessTest(unittest.TestCase):
    def test_invalid_configuration_exits_with_code_2(self):
        process = start({"APP_PORT": "abc"})
        _, stderr = process.communicate(timeout=10)
        self.assertEqual(process.returncode, 2)
        report = json.loads(stderr.strip().splitlines()[-1])
        self.assertEqual(report["errors"], ["APP_PORT: must be an integer"])

    def test_sigterm_finishes_the_request_and_exits_zero(self):
        process = start({"APP_PORT": "0", "APP_SHUTDOWN_GRACE_SECONDS": "5"})
        self.addCleanup(lambda: process.poll() is None and process.kill())
        first = json.loads(process.stdout.readline())
        self.assertEqual(first["message"], "listening")
        port = first["port"]
        results = []

        def call():
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            connection.request("GET", "/slow?ms=800")
            response = connection.getresponse()
            results.append((response.status, response.read()))
            connection.close()

        client = threading.Thread(target=call)
        client.start()
        threading.Event().wait(0.3)
        process.send_signal(signal.SIGTERM)
        client.join(timeout=10)
        self.assertEqual(process.wait(timeout=10), 0)
        self.assertEqual(results[0][0], 200)
        messages = [json.loads(line)["message"] for line in process.stdout.read().splitlines()]
        self.assertIn("shutdown started", messages)
        self.assertEqual(messages[-1], "shutdown complete")

    def test_every_stdout_line_is_json(self):
        process = start({"APP_PORT": "0"})
        self.addCleanup(lambda: process.poll() is None and process.kill())
        json.loads(process.stdout.readline())
        process.send_signal(signal.SIGTERM)
        process.wait(timeout=10)
        for line in process.stdout.read().splitlines():
            json.loads(line)


if __name__ == "__main__":
    unittest.main()
