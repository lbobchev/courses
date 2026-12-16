import os
import pathlib
import ssl
import unittest

from tlslab import EchoServer, cert_days_left, client_context, fetch, peer_common_name, server_context

CERTS = pathlib.Path(os.environ["CERT_DIR"]) if "CERT_DIR" in os.environ else None


def path(name):
    if CERTS is None:
        raise RuntimeError("CERT_DIR is not set. Run the tests with make test.")
    return str(CERTS / name)


def good_client():
    return client_context(path("ca.pem"), path("client.pem"), path("client.key"))


def good_server_context():
    return server_context(path("server.pem"), path("server.key"), path("ca.pem"))


class UnitTests(unittest.TestCase):
    def test_peer_common_name(self):
        cert = {"subject": ((("organizationName", "Org"),), (("commonName", "alice"),))}
        self.assertEqual(peer_common_name(cert), "alice")

    def test_peer_common_name_missing(self):
        self.assertIsNone(peer_common_name({"subject": ((("organizationName", "Org"),),)}))
        self.assertIsNone(peer_common_name({}))
        self.assertIsNone(peer_common_name(None))

    def test_days_left(self):
        cert = {"notAfter": "Jan  1 00:00:00 2030 GMT"}
        now = ssl.cert_time_to_seconds("Dec 22 00:00:00 2029 GMT")
        self.assertEqual(cert_days_left(cert, now), 10)

    def test_days_left_partial_day_rounds_down(self):
        cert = {"notAfter": "Jan  1 00:00:00 2030 GMT"}
        now = ssl.cert_time_to_seconds("Dec 31 12:00:00 2029 GMT")
        self.assertEqual(cert_days_left(cert, now), 0)

    def test_days_left_negative_when_expired(self):
        cert = {"notAfter": "Jan  1 00:00:00 2030 GMT"}
        now = ssl.cert_time_to_seconds("Jan  3 00:00:00 2030 GMT")
        self.assertEqual(cert_days_left(cert, now), -2)

    def test_server_context_settings(self):
        context = good_server_context()
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)

    def test_server_context_without_client_auth(self):
        context = server_context(path("server.pem"), path("server.key"), path("ca.pem"), require_client_cert=False)
        self.assertEqual(context.verify_mode, ssl.CERT_NONE)

    def test_client_context_settings(self):
        context = good_client()
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)


class HandshakeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = EchoServer(good_server_context()).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()

    def call(self, context, hostname="localhost", message=b"ping", session=None):
        return fetch("127.0.0.1", self.server.port, context, hostname, message, session)

    def test_mutual_tls_works(self):
        result = self.call(good_client())
        self.assertEqual(result.reply, b"hello alice: ping\n")

    def test_connection_facts(self):
        info = self.call(good_client()).info
        self.assertEqual(info["version"], "TLSv1.3")
        self.assertEqual(info["alpn"], "echo/1")
        self.assertEqual(info["peer_cn"], "localhost")
        self.assertTrue(info["cipher"].startswith("TLS_"))
        self.assertIn(info["days_left"], (28, 29, 30))

    def test_ip_address_in_san_works(self):
        self.assertEqual(self.call(good_client(), "127.0.0.1").reply, b"hello alice: ping\n")

    def test_wrong_host_name_fails(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.call(good_client(), "example.invalid")

    def test_server_signed_by_unknown_ca_fails(self):
        context = client_context(path("rogue-ca.pem"), path("client.pem"), path("client.key"))
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.call(context)

    def test_no_client_certificate_fails(self):
        context = client_context(path("ca.pem"))
        with self.assertRaises((ssl.SSLError, ConnectionError)):
            self.call(context)

    def test_client_certificate_from_wrong_ca_fails(self):
        context = client_context(path("ca.pem"), path("rogue-client.pem"), path("rogue-client.key"))
        with self.assertRaises((ssl.SSLError, ConnectionError)):
            self.call(context)

    def test_tls12_client_fails(self):
        context = good_client()
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.maximum_version = ssl.TLSVersion.TLSv1_2
        with self.assertRaises(ssl.SSLError):
            self.call(context)

    def test_session_resumption(self):
        context = good_client()
        first = self.call(context)
        self.assertFalse(first.reused)
        second = self.call(context, session=first.session)
        self.assertTrue(second.reused)
        self.assertEqual(second.reply, b"hello alice: ping\n")


class OptionalClientAuthTests(unittest.TestCase):
    def test_anonymous_client_is_allowed_when_not_required(self):
        context = server_context(path("server.pem"), path("server.key"), path("ca.pem"), require_client_cert=False)
        server = EchoServer(context).start()
        try:
            result = fetch("127.0.0.1", server.port, client_context(path("ca.pem")), "localhost", b"hi")
        finally:
            server.stop()
        self.assertEqual(result.reply, b"hello anonymous: hi\n")


class RogueServerTests(unittest.TestCase):
    def test_client_rejects_server_from_wrong_ca(self):
        context = server_context(path("rogue-server.pem"), path("rogue-server.key"), path("ca.pem"))
        server = EchoServer(context).start()
        try:
            with self.assertRaises(ssl.SSLCertVerificationError):
                fetch("127.0.0.1", server.port, good_client(), "localhost", b"x")
        finally:
            server.stop()


if __name__ == "__main__":
    unittest.main()
