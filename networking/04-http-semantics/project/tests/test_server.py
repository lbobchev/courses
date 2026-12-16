import socket
import unittest

from httpcore import Resource, etag_for
from server import HttpServer

RESOURCES = {
    "/": Resource("text/plain; charset=utf-8", b"hello\n"),
    "/stream": Resource("text/plain; charset=utf-8", b"0123456789" * 3, chunked=True),
}


class Client:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=3)
        self.buf = b""

    def send(self, data):
        self.sock.sendall(data)

    def read_response(self, is_head=False):
        while b"\r\n\r\n" not in self.buf:
            self._fill()
        head, _, rest = self.buf.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        headers = {}
        for line in lines[1:]:
            name, _, value = line.partition(":")
            headers[name.lower()] = value.strip()
        status = int(lines[0].split(" ")[1])
        self.buf = rest
        body = b""
        if headers.get("transfer-encoding") == "chunked":
            while not self.buf.endswith(b"0\r\n\r\n"):
                self._fill()
            body, self.buf = self.buf, b""
        elif "content-length" in headers and not is_head and status != 304:
            size = int(headers["content-length"])
            while len(self.buf) < size:
                self._fill()
            body, self.buf = self.buf[:size], self.buf[size:]
        return status, headers, body

    def _fill(self):
        data = self.sock.recv(4096)
        if not data:
            raise EOFError
        self.buf += data

    def closed_by_peer(self):
        try:
            return self.sock.recv(1) == b""
        except (ConnectionError, TimeoutError):
            return True

    def close(self):
        self.sock.close()


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HttpServer(RESOURCES).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()

    def client(self):
        client = Client(self.server.port)
        self.addCleanup(client.close)
        return client

    def test_get(self):
        client = self.client()
        client.send(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        status, headers, body = client.read_response()
        self.assertEqual((status, body), (200, b"hello\n"))
        self.assertEqual(headers["etag"], etag_for(b"hello\n"))

    def test_keep_alive_two_requests(self):
        client = self.client()
        for _ in range(2):
            client.send(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
            self.assertEqual(client.read_response()[0], 200)

    def test_pipelined_requests(self):
        client = self.client()
        client.send(b"GET / HTTP/1.1\r\nHost: x\r\n\r\nGET /nope HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertEqual(client.read_response()[0], 200)
        self.assertEqual(client.read_response()[0], 404)

    def test_request_split_in_pieces(self):
        client = self.client()
        raw = b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"
        for i in range(0, len(raw), 5):
            client.send(raw[i:i + 5])
        self.assertEqual(client.read_response()[0], 200)

    def test_connection_close(self):
        client = self.client()
        client.send(b"GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n")
        status, headers, _ = client.read_response()
        self.assertEqual((status, headers["connection"]), (200, "close"))
        self.assertTrue(client.closed_by_peer())

    def test_http10_closes(self):
        client = self.client()
        client.send(b"GET / HTTP/1.0\r\n\r\n")
        self.assertEqual(client.read_response()[0], 200)
        self.assertTrue(client.closed_by_peer())

    def test_head(self):
        client = self.client()
        client.send(b"HEAD / HTTP/1.1\r\nHost: x\r\n\r\nGET / HTTP/1.1\r\nHost: x\r\n\r\n")
        status, headers, body = client.read_response(is_head=True)
        self.assertEqual((status, headers["content-length"], body), (200, "6", b""))
        self.assertEqual(client.read_response()[2], b"hello\n")

    def test_conditional_get_304(self):
        client = self.client()
        tag = etag_for(b"hello\n")
        client.send(f"GET / HTTP/1.1\r\nHost: x\r\nIf-None-Match: {tag}\r\n\r\n".encode())
        status, headers, body = client.read_response()
        self.assertEqual((status, body), (304, b""))
        self.assertNotIn("content-length", headers)
        client.send(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertEqual(client.read_response()[0], 200)

    def test_chunked_response(self):
        client = self.client()
        client.send(b"GET /stream HTTP/1.1\r\nHost: x\r\n\r\n")
        status, headers, body = client.read_response()
        self.assertEqual(headers["transfer-encoding"], "chunked")
        self.assertNotIn("content-length", headers)
        self.assertTrue(body.startswith(b"a\r\n0123456789\r\n"))
        self.assertTrue(body.endswith(b"0\r\n\r\n"))

    def test_post_with_body_gets_405_and_connection_stays_in_sync(self):
        client = self.client()
        client.send(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 5\r\n\r\nhelloGET / HTTP/1.1\r\nHost: x\r\n\r\n")
        status, headers, _ = client.read_response()
        self.assertEqual((status, headers["allow"]), (405, "GET, HEAD"))
        self.assertEqual(client.read_response()[0], 200)

    def test_chunked_request_body_is_consumed(self):
        client = self.client()
        client.send(b"POST / HTTP/1.1\r\nHost: x\r\nTransfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n0\r\n\r\nGET / HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertEqual(client.read_response()[0], 405)
        self.assertEqual(client.read_response()[0], 200)

    def test_smuggling_shape_is_400_and_closed(self):
        client = self.client()
        client.send(
            b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 4\r\nTransfer-Encoding: chunked\r\n\r\n"
            b"0\r\n\r\nGET /nope HTTP/1.1\r\nHost: x\r\n\r\n"
        )
        status, _, _ = client.read_response()
        self.assertEqual(status, 400)
        self.assertTrue(client.closed_by_peer())

    def test_bad_request_closes(self):
        client = self.client()
        client.send(b"GET / HTTP/1.1\r\n\r\n")
        self.assertEqual(client.read_response()[0], 400)
        self.assertTrue(client.closed_by_peer())

    def test_oversized_header_431(self):
        client = self.client()
        client.send(b"GET / HTTP/1.1\r\nHost: x\r\nX: " + b"a" * 9000)
        self.assertEqual(client.read_response()[0], 431)

    def test_oversized_body_413(self):
        client = self.client()
        client.send(b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 999999\r\n\r\n")
        self.assertEqual(client.read_response()[0], 413)


if __name__ == "__main__":
    unittest.main()
