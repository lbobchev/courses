import base64
import os
import socket
import unittest

from server import WsServer
from ws import OP_BINARY, OP_CLOSE, OP_CONTINUATION, OP_PING, OP_PONG, OP_TEXT, accept_key, decode_frame, encode_close, encode_frame


class WsClient:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=3)
        self.buf = b""

    def close(self):
        self.sock.close()

    def send_raw(self, data):
        self.sock.sendall(data)

    def read_until(self, marker):
        while marker not in self.buf:
            self.fill()
        head, _, self.buf = self.buf.partition(marker)
        return head

    def fill(self):
        data = self.sock.recv(65536)
        if not data:
            raise EOFError
        self.buf += data

    def handshake(self):
        key = base64.b64encode(os.urandom(16)).decode()
        request = (
            f"GET /echo HTTP/1.1\r\nHost: 127.0.0.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.send_raw(request.encode())
        head = self.read_until(b"\r\n\r\n").decode()
        return key, head

    def send(self, opcode, payload, fin=True):
        self.send_raw(encode_frame(opcode, payload, fin, os.urandom(4)))

    def recv(self):
        while True:
            result = decode_frame(self.buf, False)
            if result:
                frame, used = result
                self.buf = self.buf[used:]
                return frame
            self.fill()

    def at_eof(self):
        try:
            return self.sock.recv(1) == b""
        except (ConnectionError, TimeoutError):
            return True


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = WsServer(max_message=100000).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()

    def connect(self):
        client = WsClient(self.server.port)
        self.addCleanup(client.close)
        return client

    def test_handshake_accept_header(self):
        client = self.connect()
        key, head = client.handshake()
        self.assertTrue(head.startswith("HTTP/1.1 101"))
        self.assertIn(f"Sec-WebSocket-Accept: {accept_key(key)}", head)

    def test_text_echo(self):
        client = self.connect()
        client.handshake()
        client.send(OP_TEXT, "grüße".encode())
        frame = client.recv()
        self.assertEqual((frame.opcode, frame.payload), (OP_TEXT, "grüße".encode()))

    def test_many_messages_on_one_connection(self):
        client = self.connect()
        client.handshake()
        for i in range(20):
            client.send(OP_TEXT, f"m{i}".encode())
            self.assertEqual(client.recv().payload, f"m{i}".encode())

    def test_large_binary_message(self):
        client = self.connect()
        client.handshake()
        payload = os.urandom(70000)
        client.send(OP_BINARY, payload)
        frame = client.recv()
        self.assertEqual((frame.opcode, frame.payload), (OP_BINARY, payload))

    def test_fragmented_message(self):
        client = self.connect()
        client.handshake()
        client.send(OP_TEXT, b"Hel", fin=False)
        client.send(OP_CONTINUATION, b"lo")
        frame = client.recv()
        self.assertEqual((frame.fin, frame.payload), (True, b"Hello"))

    def test_ping_pong(self):
        client = self.connect()
        client.handshake()
        client.send(OP_PING, b"are you there")
        frame = client.recv()
        self.assertEqual((frame.opcode, frame.payload), (OP_PONG, b"are you there"))

    def test_close_handshake(self):
        client = self.connect()
        client.handshake()
        client.send(OP_CLOSE, encode_close(1000, "done"))
        frame = client.recv()
        self.assertEqual((frame.opcode, frame.payload), (OP_CLOSE, encode_close(1000)))
        self.assertTrue(client.at_eof())

    def test_unmasked_frame_is_protocol_error(self):
        client = self.connect()
        client.handshake()
        client.send_raw(encode_frame(OP_TEXT, b"x"))
        frame = client.recv()
        self.assertEqual((frame.opcode, frame.payload), (OP_CLOSE, encode_close(1002)))
        self.assertTrue(client.at_eof())

    def test_too_big_message(self):
        client = self.connect()
        client.handshake()
        client.send(OP_BINARY, b"a" * 100001)
        self.assertEqual(client.recv().payload, encode_close(1009))

    def test_plain_http_request_gets_400(self):
        client = self.connect()
        client.send_raw(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertTrue(client.read_until(b"\r\n\r\n").startswith(b"HTTP/1.1 400"))
        self.assertTrue(client.at_eof())

    def test_two_clients_are_independent(self):
        first, second = self.connect(), self.connect()
        first.handshake()
        second.handshake()
        first.send(OP_TEXT, b"one")
        second.send(OP_TEXT, b"two")
        self.assertEqual(second.recv().payload, b"two")
        self.assertEqual(first.recv().payload, b"one")


if __name__ == "__main__":
    unittest.main()
