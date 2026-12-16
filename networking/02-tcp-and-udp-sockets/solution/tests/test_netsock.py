import socket
import threading
import time
import unittest

import netsock


def pair():
    return socket.socketpair()


def feed_slowly(sock, data, step=1):
    for i in range(0, len(data), step):
        sock.sendall(data[i:i + step])


class Options(unittest.TestCase):
    def test_listener_uses_reuseaddr_and_a_free_port(self):
        with netsock.make_listener("127.0.0.1", 0, 5) as sock:
            self.assertNotEqual(sock.getsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR), 0)
            host, port = sock.getsockname()
            self.assertEqual(host, "127.0.0.1")
            self.assertGreater(port, 0)

    def test_listener_accepts_a_client(self):
        with netsock.make_listener() as listener:
            with socket.create_connection(listener.getsockname(), timeout=2):
                conn, _ = listener.accept()
                conn.close()

    def test_tune_sets_nodelay(self):
        with socket.socket() as sock:
            netsock.tune_connection(sock)
            self.assertNotEqual(sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY), 0)

    def test_tune_sets_keepalive(self):
        with socket.socket() as sock:
            netsock.tune_connection(sock, keepalive=(60, 10, 4))
            self.assertNotEqual(sock.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE), 0)
            self.assertEqual(sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE), 60)
            self.assertEqual(sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL), 10)
            self.assertEqual(sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT), 4)


class RecvExact(unittest.TestCase):
    def test_collects_small_pieces(self):
        a, b = pair()
        with a, b:
            writer = threading.Thread(target=feed_slowly, args=(a, b"abcdefghij"))
            writer.start()
            self.assertEqual(netsock.recv_exact(b, 10), b"abcdefghij")
            writer.join()

    def test_zero_bytes(self):
        a, b = pair()
        with a, b:
            self.assertEqual(netsock.recv_exact(b, 0), b"")

    def test_closed_connection_raises_with_counts(self):
        a, b = pair()
        with b:
            a.sendall(b"abc")
            a.close()
            with self.assertRaises(netsock.IncompleteRead) as ctx:
                netsock.recv_exact(b, 10)
            self.assertEqual((ctx.exception.received, ctx.exception.expected), (3, 10))
            self.assertIsInstance(ctx.exception, ConnectionError)


class Messages(unittest.TestCase):
    def test_round_trip(self):
        a, b = pair()
        with a, b:
            for payload in [b"", b"x", b"hello world", bytes(range(256)) * 10]:
                netsock.send_msg(a, payload)
                self.assertEqual(netsock.recv_msg(b), payload)

    def test_wire_format_is_a_big_endian_length_then_data(self):
        a, b = pair()
        with a, b:
            netsock.send_msg(a, b"abc")
            self.assertEqual(netsock.recv_exact(b, 7), b"\x00\x00\x00\x03abc")

    def test_two_messages_sent_together_are_read_apart(self):
        a, b = pair()
        with a, b:
            a.sendall(b"\x00\x00\x00\x02hi\x00\x00\x00\x03you")
            self.assertEqual(netsock.recv_msg(b), b"hi")
            self.assertEqual(netsock.recv_msg(b), b"you")

    def test_message_sent_one_byte_at_a_time(self):
        a, b = pair()
        with a, b:
            data = netsock.encode_msg(b"slow message")
            writer = threading.Thread(target=feed_slowly, args=(a, data))
            writer.start()
            self.assertEqual(netsock.recv_msg(b), b"slow message")
            writer.join()

    def test_large_message(self):
        a, b = pair()
        payload = b"0123456789abcdef" * (1 << 16)
        with a, b:
            writer = threading.Thread(target=netsock.send_msg, args=(a, payload))
            writer.start()
            self.assertEqual(netsock.recv_msg(b, max_size=2 << 20), payload)
            writer.join()

    def test_clean_end_of_stream_gives_none(self):
        a, b = pair()
        with b:
            netsock.send_msg(a, b"last")
            a.close()
            self.assertEqual(netsock.recv_msg(b), b"last")
            self.assertIsNone(netsock.recv_msg(b))

    def test_end_of_stream_inside_a_header_is_an_error(self):
        a, b = pair()
        with b:
            a.sendall(b"\x00\x00")
            a.close()
            with self.assertRaises(ConnectionError):
                netsock.recv_msg(b)

    def test_end_of_stream_inside_a_body_is_an_error(self):
        a, b = pair()
        with b:
            a.sendall(b"\x00\x00\x00\x09abc")
            a.close()
            with self.assertRaises(ConnectionError):
                netsock.recv_msg(b)

    def test_length_above_the_limit_is_rejected_before_reading_the_body(self):
        a, b = pair()
        with a, b:
            a.sendall(b"\xff\xff\xff\xff")
            with self.assertRaises(ValueError):
                netsock.recv_msg(b, max_size=1024)


class Decoder(unittest.TestCase):
    def test_one_byte_at_a_time(self):
        decoder = netsock.FrameDecoder()
        out = []
        for byte in netsock.encode_msg(b"hello") + netsock.encode_msg(b""):
            out += decoder.feed(bytes([byte]))
        self.assertEqual(out, [b"hello", b""])

    def test_many_messages_in_one_chunk(self):
        decoder = netsock.FrameDecoder()
        chunk = b"".join(netsock.encode_msg(m) for m in [b"a", b"bb", b"ccc"])
        self.assertEqual(decoder.feed(chunk), [b"a", b"bb", b"ccc"])

    def test_partial_message_waits(self):
        decoder = netsock.FrameDecoder()
        data = netsock.encode_msg(b"payload")
        self.assertEqual(decoder.feed(data[:6]), [])
        self.assertEqual(decoder.feed(data[6:]), [b"payload"])

    def test_oversize_length_raises(self):
        decoder = netsock.FrameDecoder(max_size=8)
        with self.assertRaises(ValueError):
            decoder.feed(netsock.encode_msg(b"123456789"))

    def test_leaves_the_tail_for_the_next_call(self):
        decoder = netsock.FrameDecoder()
        data = netsock.encode_msg(b"one") + netsock.encode_msg(b"two")
        self.assertEqual(decoder.feed(data[:10]), [b"one"])
        self.assertEqual(decoder.feed(data[10:]), [b"two"])


class ServerCase(unittest.TestCase):
    max_size = 1 << 20

    def setUp(self):
        self.server = netsock.EchoServer(max_size=self.max_size)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()

    def tearDown(self):
        self.server.stop()
        self.thread.join(5)
        self.server.close()

    def connect(self):
        sock = socket.create_connection(self.server.address, timeout=5)
        self.addCleanup(sock.close)
        return sock


class EchoBasics(ServerCase):
    def test_echo(self):
        sock = self.connect()
        for payload in [b"hello", b"", b"x" * 1000]:
            netsock.send_msg(sock, payload)
            self.assertEqual(netsock.recv_msg(sock), payload)

    def test_many_messages_in_one_write(self):
        sock = self.connect()
        sock.sendall(b"".join(netsock.encode_msg(b"m%d" % i) for i in range(50)))
        for i in range(50):
            self.assertEqual(netsock.recv_msg(sock), b"m%d" % i)

    def test_message_split_over_many_writes(self):
        sock = self.connect()
        data = netsock.encode_msg(b"split me")
        for i in range(len(data)):
            sock.sendall(data[i:i + 1])
            time.sleep(0.001)
        self.assertEqual(netsock.recv_msg(sock), b"split me")

    def test_many_clients_at_once(self):
        errors = []

        def client(n):
            try:
                with socket.create_connection(self.server.address, timeout=5) as sock:
                    for i in range(20):
                        payload = f"client {n} message {i}".encode()
                        netsock.send_msg(sock, payload)
                        if netsock.recv_msg(sock) != payload:
                            errors.append(n)
            except Exception as error:
                errors.append(error)

        threads = [threading.Thread(target=client, args=(n,)) for n in range(25)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(10)
        self.assertEqual(errors, [])

    def test_half_close_still_gets_all_echoes(self):
        sock = self.connect()
        sock.sendall(b"".join(netsock.encode_msg(b"line %d" % i) for i in range(5)))
        sock.shutdown(socket.SHUT_WR)
        got = []
        while (message := netsock.recv_msg(sock)) is not None:
            got.append(message)
        self.assertEqual(got, [b"line %d" % i for i in range(5)])


class EchoRobustness(ServerCase):
    max_size = 4096

    def test_large_echo_does_not_deadlock(self):
        sock = self.connect()
        payload = b"z" * 4000
        count = 400
        sender = threading.Thread(target=lambda: sock.sendall(netsock.encode_msg(payload) * count))
        sender.start()
        for _ in range(count):
            self.assertEqual(netsock.recv_msg(sock, 4096), payload)
        sender.join(5)

    def test_oversize_message_closes_only_that_client(self):
        bad = self.connect()
        good = self.connect()
        bad.sendall(b"\x00\x01\x00\x00")
        self.assertEqual(bad.recv(10), b"")
        netsock.send_msg(good, b"still here")
        self.assertEqual(netsock.recv_msg(good), b"still here")

    def test_client_that_never_reads_does_not_block_others(self):
        lazy = self.connect()
        lazy.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
        chunk = netsock.encode_msg(b"q" * 4000)
        lazy.setblocking(False)
        for _ in range(2000):
            try:
                lazy.send(chunk)
            except BlockingIOError:
                break
        good = self.connect()
        netsock.send_msg(good, b"ping")
        self.assertEqual(netsock.recv_msg(good), b"ping")

    def test_abrupt_disconnect_does_not_stop_the_server(self):
        gone = self.connect()
        gone.sendall(b"\x00\x00\x00\x10partial")
        gone.close()
        time.sleep(0.05)
        good = self.connect()
        netsock.send_msg(good, b"ok")
        self.assertEqual(netsock.recv_msg(good), b"ok")


class FakeUdpServer:
    def __init__(self, drop=0):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(0.02)
        self.address = self.sock.getsockname()
        self.drop = drop
        self.seen = 0
        self.stopping = False
        self.thread = threading.Thread(target=self.run)
        self.thread.start()

    def run(self):
        while not self.stopping:
            try:
                data, peer = self.sock.recvfrom(65535)
            except TimeoutError:
                continue
            self.seen += 1
            if self.seen > self.drop:
                self.sock.sendto(b"re:" + data, peer)

    def close(self):
        self.stopping = True
        self.thread.join(2)
        self.sock.close()


class UdpRequest(unittest.TestCase):
    def serve(self, drop=0):
        server = FakeUdpServer(drop)
        self.addCleanup(server.close)
        return server

    def test_reply_on_first_try(self):
        server = self.serve()
        self.assertEqual(netsock.udp_request(server.address, b"ping", timeout=0.5), b"re:ping")
        self.assertEqual(server.seen, 1)

    def test_retries_after_loss(self):
        server = self.serve(drop=2)
        reply = netsock.udp_request(server.address, b"data", timeout=0.05, retries=3)
        self.assertEqual(reply, b"re:data")
        self.assertEqual(server.seen, 3)

    def test_gives_up_after_the_last_retry(self):
        server = self.serve(drop=100)
        with self.assertRaises(TimeoutError):
            netsock.udp_request(server.address, b"data", timeout=0.02, retries=2)
        self.assertEqual(server.seen, 3)

    def test_each_attempt_waits_longer(self):
        server = self.serve(drop=100)
        start = time.monotonic()
        with self.assertRaises(TimeoutError):
            netsock.udp_request(server.address, b"data", timeout=0.05, retries=2)
        self.assertGreaterEqual(time.monotonic() - start, 0.05 + 0.1 + 0.2 - 0.01)

    def test_zero_retries_sends_once(self):
        server = self.serve(drop=100)
        with self.assertRaises(TimeoutError):
            netsock.udp_request(server.address, b"data", timeout=0.02, retries=0)
        self.assertEqual(server.seen, 1)


if __name__ == "__main__":
    unittest.main()
