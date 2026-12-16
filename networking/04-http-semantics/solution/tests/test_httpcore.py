import unittest

from httpcore import (
    HttpError,
    Limits,
    Request,
    Resource,
    Response,
    body_framing,
    decode_chunked,
    encode_chunked,
    etag_for,
    if_none_match_hit,
    keep_alive,
    parse_head,
    respond,
    serialize_response,
)

GET = b"GET /a?x=1 HTTP/1.1\r\nHost: example.test\r\nAccept: text/html\r\n\r\n"


def status_of(func, *args):
    try:
        func(*args)
    except HttpError as error:
        return error.status
    return None


class ParseHeadTests(unittest.TestCase):
    def test_simple_get(self):
        request, used = parse_head(GET)
        self.assertEqual(used, len(GET))
        self.assertEqual((request.method, request.target, request.version), ("GET", "/a?x=1", "HTTP/1.1"))
        self.assertEqual(request.header("ACCEPT"), "text/html")

    def test_incomplete_returns_none(self):
        self.assertIsNone(parse_head(GET[:-2]))
        self.assertIsNone(parse_head(b""))

    def test_pipelined_bytes_stay_unused(self):
        request, used = parse_head(GET + b"GET /b HTTP/1.1\r\n")
        self.assertEqual(used, len(GET))

    def test_value_whitespace_trimmed(self):
        request, _ = parse_head(b"GET / HTTP/1.1\r\nHost:   h  \t\r\n\r\n")
        self.assertEqual(request.header("host"), "h")

    def test_header_names_lowercase(self):
        request, _ = parse_head(b"GET / HTTP/1.1\r\nHOST: h\r\nX-Y: 1\r\n\r\n")
        self.assertEqual([n for n, _ in request.headers], ["host", "x-y"])

    def test_http10_needs_no_host(self):
        request, _ = parse_head(b"GET / HTTP/1.0\r\n\r\n")
        self.assertEqual(request.version, "HTTP/1.0")

    def test_http11_without_host_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\n\r\n"), 400)

    def test_two_host_headers_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\nHost: a\r\nHost: b\r\n\r\n"), 400)

    def test_space_before_colon_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\nHost : a\r\n\r\n"), 400)

    def test_obs_fold_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\nHost: a\r\n b\r\n\r\n"), 400)

    def test_bare_lf_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\nHost: a\nX: b\r\n\r\n"), 400)

    def test_bare_cr_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\nHost: a\rX: b\r\n\r\n"), 400)

    def test_nul_in_value_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\nHost: a\x00b\r\n\r\n"), 400)

    def test_request_line_with_two_spaces_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET  / HTTP/1.1\r\nHost: a\r\n\r\n"), 400)

    def test_bad_method_is_400(self):
        self.assertEqual(status_of(parse_head, b"G@T / HTTP/1.1\r\nHost: a\r\n\r\n"), 400)

    def test_http2_version_is_505(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/2.0\r\nHost: a\r\n\r\n"), 505)

    def test_garbage_version_is_400(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTX/1.1\r\nHost: a\r\n\r\n"), 400)

    def test_target_must_start_with_slash(self):
        self.assertEqual(status_of(parse_head, b"GET foo HTTP/1.1\r\nHost: a\r\n\r\n"), 400)

    def test_asterisk_target_allowed(self):
        request, _ = parse_head(b"OPTIONS * HTTP/1.1\r\nHost: a\r\n\r\n")
        self.assertEqual(request.target, "*")

    def test_long_target_is_414(self):
        raw = b"GET /" + b"a" * 3000 + b" HTTP/1.1\r\nHost: a\r\n\r\n"
        self.assertEqual(status_of(parse_head, raw), 414)

    def test_large_head_is_431(self):
        raw = b"GET / HTTP/1.1\r\nHost: a\r\nX: " + b"a" * 9000 + b"\r\n\r\n"
        self.assertEqual(status_of(parse_head, raw), 431)

    def test_large_incomplete_head_is_431(self):
        self.assertEqual(status_of(parse_head, b"GET / HTTP/1.1\r\nX: " + b"a" * 9000), 431)

    def test_too_many_headers_is_431(self):
        raw = b"GET / HTTP/1.1\r\nHost: a\r\n" + b"".join(b"X%d: 1\r\n" % i for i in range(60)) + b"\r\n"
        self.assertEqual(status_of(parse_head, raw), 431)

    def test_custom_limit(self):
        self.assertEqual(status_of(parse_head, GET, Limits(max_head=20)), 431)


def make(headers, version="HTTP/1.1"):
    return Request("POST", "/", version, [(n.lower(), v) for n, v in headers])


class FramingTests(unittest.TestCase):
    def test_no_body(self):
        self.assertEqual(body_framing(make([("Host", "a")])), ("none", 0))

    def test_content_length(self):
        self.assertEqual(body_framing(make([("Content-Length", "12")])), ("length", 12))

    def test_zero_length_is_none(self):
        self.assertEqual(body_framing(make([("Content-Length", "0")])), ("none", 0))

    def test_chunked(self):
        self.assertEqual(body_framing(make([("Transfer-Encoding", "Chunked")])), ("chunked", None))

    def test_both_is_400(self):
        headers = [("Content-Length", "3"), ("Transfer-Encoding", "chunked")]
        self.assertEqual(status_of(body_framing, make(headers)), 400)

    def test_different_lengths_is_400(self):
        self.assertEqual(status_of(body_framing, make([("Content-Length", "3"), ("Content-Length", "4")])), 400)

    def test_same_lengths_allowed(self):
        self.assertEqual(body_framing(make([("Content-Length", "3"), ("Content-Length", "3")])), ("length", 3))

    def test_length_list_is_400(self):
        self.assertEqual(status_of(body_framing, make([("Content-Length", "3, 3")])), 400)

    def test_signed_length_is_400(self):
        self.assertEqual(status_of(body_framing, make([("Content-Length", "+3")])), 400)
        self.assertEqual(status_of(body_framing, make([("Content-Length", "-1")])), 400)

    def test_non_ascii_digit_is_400(self):
        self.assertEqual(status_of(body_framing, make([("Content-Length", "٣")])), 400)

    def test_big_length_is_413(self):
        self.assertEqual(status_of(body_framing, make([("Content-Length", "70000")])), 413)

    def test_gzip_coding_is_501(self):
        self.assertEqual(status_of(body_framing, make([("Transfer-Encoding", "gzip, chunked")])), 501)

    def test_chunked_on_http10_is_400(self):
        self.assertEqual(status_of(body_framing, make([("Transfer-Encoding", "chunked")], "HTTP/1.0")), 400)


class ChunkedTests(unittest.TestCase):
    def test_decode(self):
        raw = b"5\r\nhello\r\n6\r\n world\r\n0\r\n\r\n"
        self.assertEqual(decode_chunked(raw), (b"hello world", len(raw)))

    def test_hex_size_and_extension(self):
        raw = b"A;name=v\r\n0123456789\r\n0\r\n\r\n"
        self.assertEqual(decode_chunked(raw)[0], b"0123456789")

    def test_trailers_are_skipped(self):
        raw = b"1\r\nx\r\n0\r\nX-Sum: 1\r\n\r\nNEXT"
        body, used = decode_chunked(raw)
        self.assertEqual((body, raw[used:]), (b"x", b"NEXT"))

    def test_incomplete_at_every_cut(self):
        raw = b"5\r\nhello\r\n0\r\n\r\n"
        for cut in range(len(raw)):
            self.assertIsNone(decode_chunked(raw[:cut]), cut)

    def test_bad_size_is_400(self):
        self.assertEqual(status_of(decode_chunked, b"zz\r\nab\r\n0\r\n\r\n"), 400)
        self.assertEqual(status_of(decode_chunked, b"-1\r\nab\r\n"), 400)

    def test_missing_crlf_after_data_is_400(self):
        self.assertEqual(status_of(decode_chunked, b"2\r\nabXX0\r\n\r\n"), 400)

    def test_body_limit_is_413(self):
        self.assertEqual(status_of(decode_chunked, b"10\r\n" + b"a" * 16 + b"\r\n0\r\n\r\n", 8), 413)

    def test_encode(self):
        self.assertEqual(encode_chunked([b"hello", b"", b" world"]), b"5\r\nhello\r\n6\r\n world\r\n0\r\n\r\n")

    def test_encode_empty(self):
        self.assertEqual(encode_chunked([]), b"0\r\n\r\n")

    def test_round_trip(self):
        parts = [bytes([i]) * (i + 1) for i in range(40)]
        body, _ = decode_chunked(encode_chunked(parts))
        self.assertEqual(body, b"".join(parts))


class CachingTests(unittest.TestCase):
    def test_etag_format_and_stability(self):
        tag = etag_for(b"abc")
        self.assertRegex(tag, r'^"[0-9a-f]{16}"$')
        self.assertEqual(tag, etag_for(b"abc"))
        self.assertNotEqual(tag, etag_for(b"abd"))

    def test_none_header(self):
        self.assertFalse(if_none_match_hit(None, '"a"'))

    def test_star(self):
        self.assertTrue(if_none_match_hit("*", '"a"'))

    def test_list(self):
        self.assertTrue(if_none_match_hit('"x", "a" ,"y"', '"a"'))
        self.assertFalse(if_none_match_hit('"x", "y"', '"a"'))

    def test_weak_comparison(self):
        self.assertTrue(if_none_match_hit('W/"a"', '"a"'))
        self.assertTrue(if_none_match_hit('"a"', 'W/"a"'))

    def test_no_prefix_match(self):
        self.assertFalse(if_none_match_hit('"ab"', '"a"'))


class KeepAliveTests(unittest.TestCase):
    def test_http11_default(self):
        self.assertTrue(keep_alive("HTTP/1.1", []))

    def test_http11_close(self):
        self.assertFalse(keep_alive("HTTP/1.1", [("connection", "Close")]))
        self.assertFalse(keep_alive("HTTP/1.1", [("connection", "te, close")]))

    def test_http10_default(self):
        self.assertFalse(keep_alive("HTTP/1.0", []))

    def test_http10_keep_alive(self):
        self.assertTrue(keep_alive("HTTP/1.0", [("connection", "Keep-Alive")]))


RES = {
    "/": Resource("text/plain", b"hello\n"),
    "/s": Resource("text/plain", b"abcdefghi", chunked=True),
}


def get(target, method="GET", headers=()):
    return Request(method, target, "HTTP/1.1", [("host", "h")] + [(n.lower(), v) for n, v in headers])


class RespondTests(unittest.TestCase):
    def test_get(self):
        response = respond(get("/"), RES)
        self.assertEqual((response.status, response.body), (200, b"hello\n"))
        self.assertEqual(dict(response.headers)["ETag"], etag_for(b"hello\n"))
        self.assertEqual(dict(response.headers)["Content-Type"], "text/plain")

    def test_query_ignored_for_lookup(self):
        self.assertEqual(respond(get("/?a=1"), RES).status, 200)

    def test_404(self):
        self.assertEqual(respond(get("/nope"), RES).status, 404)

    def test_405_has_allow(self):
        response = respond(get("/", "POST"), RES)
        self.assertEqual(response.status, 405)
        self.assertEqual(dict(response.headers)["Allow"], "GET, HEAD")

    def test_304(self):
        tag = etag_for(b"hello\n")
        response = respond(get("/", headers=[("If-None-Match", tag)]), RES)
        self.assertEqual((response.status, response.body), (304, b""))
        self.assertEqual(dict(response.headers)["ETag"], tag)

    def test_stale_etag_gives_200(self):
        self.assertEqual(respond(get("/", headers=[("If-None-Match", '"old"')]), RES).status, 200)

    def test_chunked_resource(self):
        response = respond(get("/s"), RES)
        self.assertEqual(b"".join(response.chunks), b"abcdefghi")
        self.assertGreater(len(response.chunks), 1)


class SerializeTests(unittest.TestCase):
    def test_fixed_body(self):
        raw = serialize_response(Response(200, [("X", "1")], b"hi"), False, True)
        self.assertEqual(raw, b"HTTP/1.1 200 OK\r\nX: 1\r\nContent-Length: 2\r\n\r\nhi")

    def test_close_header(self):
        raw = serialize_response(Response(200, [], b""), False, False)
        self.assertTrue(raw.endswith(b"Content-Length: 0\r\nConnection: close\r\n\r\n"))

    def test_head_keeps_length_drops_body(self):
        raw = serialize_response(Response(200, [], b"hello"), True, True)
        self.assertEqual(raw, b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\n")

    def test_304_has_no_length_and_no_body(self):
        raw = serialize_response(Response(304, [("ETag", '"a"')]), False, True)
        self.assertEqual(raw, b'HTTP/1.1 304 Not Modified\r\nETag: "a"\r\n\r\n')

    def test_chunked(self):
        raw = serialize_response(Response(200, [], b"", [b"ab", b"c"]), False, True)
        self.assertEqual(raw, b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n2\r\nab\r\n1\r\nc\r\n0\r\n\r\n")

    def test_chunked_head(self):
        raw = serialize_response(Response(200, [], b"", [b"ab"]), True, True)
        self.assertEqual(raw, b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n")

    def test_reason_phrases(self):
        self.assertTrue(serialize_response(Response(431), False, True).startswith(b"HTTP/1.1 431 Request Header Fields Too Large\r\n"))


if __name__ == "__main__":
    unittest.main()
