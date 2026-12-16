import unittest

from ws import (
    OP_BINARY,
    OP_CLOSE,
    OP_CONTINUATION,
    OP_PING,
    OP_PONG,
    OP_TEXT,
    Assembler,
    EchoSession,
    Frame,
    HandshakeError,
    WsError,
    accept_key,
    apply_mask,
    decode_frame,
    encode_close,
    encode_frame,
    handshake_response,
    parse_close,
    parse_handshake,
)

KEY = "dGhlIHNhbXBsZSBub25jZQ=="
MASK = bytes.fromhex("37fa213d")
REQUEST = (
    "GET /chat HTTP/1.1\r\nHost: server.example.com\r\nUpgrade: websocket\r\n"
    f"Connection: Upgrade\r\nSec-WebSocket-Key: {KEY}\r\nSec-WebSocket-Version: 13"
).encode()


def code_of(func, *args):
    try:
        func(*args)
    except WsError as error:
        return error.code
    return None


def status_of(raw):
    try:
        parse_handshake(raw)
    except HandshakeError as error:
        return error.status
    return None


class HandshakeTests(unittest.TestCase):
    def test_rfc_accept_key(self):
        self.assertEqual(accept_key(KEY), "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=")

    def test_parse_returns_key(self):
        self.assertEqual(parse_handshake(REQUEST), KEY)

    def test_response(self):
        response = handshake_response(KEY)
        self.assertTrue(response.startswith(b"HTTP/1.1 101 Switching Protocols\r\n"))
        self.assertIn(b"Sec-WebSocket-Accept: s3pPLMBiTxaQ9kYGzzhZRbK+xOo=\r\n", response)
        self.assertTrue(response.endswith(b"\r\n\r\n"))

    def test_header_case_and_token_lists(self):
        raw = REQUEST.replace(b"Upgrade: websocket", b"UPGRADE: WebSocket").replace(b"Connection: Upgrade", b"connection: keep-alive, Upgrade")
        self.assertEqual(parse_handshake(raw), KEY)

    def test_wrong_method(self):
        self.assertEqual(status_of(REQUEST.replace(b"GET", b"POST", 1)), 400)

    def test_missing_upgrade(self):
        self.assertEqual(status_of(REQUEST.replace(b"Upgrade: websocket\r\n", b"")), 400)

    def test_missing_connection(self):
        self.assertEqual(status_of(REQUEST.replace(b"Connection: Upgrade\r\n", b"")), 400)

    def test_wrong_version_is_426(self):
        self.assertEqual(status_of(REQUEST.replace(b"Version: 13", b"Version: 8")), 426)

    def test_missing_key(self):
        raw = REQUEST.replace(f"Sec-WebSocket-Key: {KEY}\r\n".encode(), b"")
        self.assertEqual(status_of(raw), 400)

    def test_key_with_wrong_length(self):
        self.assertEqual(status_of(REQUEST.replace(KEY.encode(), b"c2hvcnQ=")), 400)

    def test_key_not_base64(self):
        self.assertEqual(status_of(REQUEST.replace(KEY.encode(), b"!!!!!!!!!!!!!!!!!!!!!!==")), 400)

    def test_two_keys(self):
        self.assertEqual(status_of(REQUEST + f"\r\nSec-WebSocket-Key: {KEY}".encode()), 400)


class MaskTests(unittest.TestCase):
    def test_rfc_example(self):
        self.assertEqual(apply_mask(b"Hello", MASK), bytes.fromhex("7f9f4d5158"))

    def test_twice_gives_original(self):
        data = bytes(range(256)) * 3 + b"xyz"
        self.assertEqual(apply_mask(apply_mask(data, MASK), MASK), data)

    def test_empty(self):
        self.assertEqual(apply_mask(b"", MASK), b"")

    def test_lengths_around_key_size(self):
        for size in range(0, 12):
            data = bytes(range(size))
            expected = bytes(b ^ MASK[i % 4] for i, b in enumerate(data))
            self.assertEqual(apply_mask(data, MASK), expected, size)


class FrameTests(unittest.TestCase):
    def test_rfc_unmasked_text(self):
        self.assertEqual(encode_frame(OP_TEXT, b"Hello"), bytes.fromhex("810548656c6c6f"))

    def test_rfc_masked_text(self):
        self.assertEqual(encode_frame(OP_TEXT, b"Hello", mask_key=MASK), bytes.fromhex("818537fa213d7f9f4d5158"))

    def test_rfc_fragments(self):
        self.assertEqual(encode_frame(OP_TEXT, b"Hel", fin=False), bytes.fromhex("010348656c"))
        self.assertEqual(encode_frame(OP_CONTINUATION, b"lo"), bytes.fromhex("80026c6f"))

    def test_rfc_ping_and_pong(self):
        self.assertEqual(encode_frame(OP_PING, b"Hello"), bytes.fromhex("890548656c6c6f"))
        self.assertEqual(encode_frame(OP_PONG, b"Hello", mask_key=MASK), bytes.fromhex("8a8537fa213d7f9f4d5158"))

    def test_length_forms(self):
        self.assertEqual(encode_frame(OP_BINARY, b"a" * 125)[:2], bytes.fromhex("827d"))
        self.assertEqual(encode_frame(OP_BINARY, b"a" * 126)[:4], bytes.fromhex("827e007e"))
        self.assertEqual(encode_frame(OP_BINARY, b"a" * 65535)[:4], bytes.fromhex("827effff"))
        self.assertEqual(encode_frame(OP_BINARY, b"a" * 65536)[:10], bytes.fromhex("827f0000000000010000"))

    def test_control_frame_limits(self):
        self.assertRaises(ValueError, encode_frame, OP_PING, b"a" * 126)
        self.assertRaises(ValueError, encode_frame, OP_CLOSE, b"", False)

    def test_decode_rfc_masked(self):
        frame, used = decode_frame(bytes.fromhex("818537fa213d7f9f4d5158"), True)
        self.assertEqual((frame, used), (Frame(True, OP_TEXT, b"Hello"), 11))

    def test_decode_unmasked_for_client(self):
        frame, used = decode_frame(bytes.fromhex("810548656c6c6f"), False)
        self.assertEqual((frame.payload, used), (b"Hello", 7))

    def test_round_trip_all_sizes(self):
        for size in (0, 1, 125, 126, 127, 65535, 65536, 70000):
            raw = encode_frame(OP_BINARY, bytes(size), mask_key=MASK)
            frame, used = decode_frame(raw, True)
            self.assertEqual((len(frame.payload), used), (size, len(raw)), size)

    def test_incomplete_at_every_cut(self):
        raw = encode_frame(OP_TEXT, b"x" * 200, mask_key=MASK)
        for cut in (0, 1, 2, 3, 4, 5, 6, 7, 100, len(raw) - 1):
            self.assertIsNone(decode_frame(raw[:cut], True), cut)

    def test_next_frame_stays(self):
        one = encode_frame(OP_TEXT, b"a", mask_key=MASK)
        two = encode_frame(OP_TEXT, b"b", mask_key=MASK)
        _, used = decode_frame(one + two, True)
        self.assertEqual(used, len(one))

    def test_server_rejects_unmasked(self):
        self.assertEqual(code_of(decode_frame, encode_frame(OP_TEXT, b"x"), True), 1002)

    def test_client_rejects_masked(self):
        self.assertEqual(code_of(decode_frame, encode_frame(OP_TEXT, b"x", mask_key=MASK), False), 1002)

    def test_reserved_bits(self):
        raw = bytearray(encode_frame(OP_TEXT, b"x"))
        raw[0] |= 0x40
        self.assertEqual(code_of(decode_frame, bytes(raw), False), 1002)

    def test_unknown_opcodes(self):
        for opcode in (3, 7, 11, 15):
            self.assertEqual(code_of(decode_frame, bytes([0x80 | opcode, 0]), False), 1002, opcode)

    def test_fragmented_control_frame(self):
        self.assertEqual(code_of(decode_frame, bytes([0x09, 0]), False), 1002)

    def test_long_control_frame(self):
        self.assertEqual(code_of(decode_frame, bytes([0x89, 126, 0, 126]) + bytes(126), False), 1002)

    def test_length_not_minimal(self):
        self.assertEqual(code_of(decode_frame, bytes([0x82, 126, 0, 5]) + bytes(5), False), 1002)
        self.assertEqual(code_of(decode_frame, bytes([0x82, 127]) + (100).to_bytes(8, "big") + bytes(100), False), 1002)

    def test_64_bit_length_with_top_bit(self):
        raw = bytes([0x82, 127]) + (2**63 + 5).to_bytes(8, "big")
        self.assertEqual(code_of(decode_frame, raw, False), 1002)

    def test_payload_limit_checked_before_payload_arrives(self):
        raw = bytes([0x82, 127]) + (10_000_000).to_bytes(8, "big")
        self.assertEqual(code_of(decode_frame, raw, False, 1000), 1009)


class CloseTests(unittest.TestCase):
    def test_encode(self):
        self.assertEqual(encode_close(1000, "bye"), b"\x03\xe8bye")
        self.assertEqual(encode_close(), b"")

    def test_parse(self):
        self.assertEqual(parse_close(b"\x03\xe8bye"), (1000, "bye"))

    def test_empty_means_no_status(self):
        self.assertEqual(parse_close(b""), (1005, ""))

    def test_one_byte_is_error(self):
        self.assertEqual(code_of(parse_close, b"\x03"), 1002)

    def test_codes(self):
        good = (1000, 1001, 1002, 1003, 1007, 1008, 1009, 1010, 1011, 3000, 4999)
        bad = (0, 999, 1004, 1005, 1006, 1015, 2999, 5000)
        for code in good:
            self.assertEqual(parse_close(encode_close(code)), (code, ""), code)
        for code in bad:
            self.assertEqual(code_of(parse_close, encode_close(code)), 1002, code)

    def test_reason_must_be_utf8(self):
        self.assertEqual(code_of(parse_close, b"\x03\xe8\xff\xfe"), 1007)


def data(opcode, payload, fin=True):
    return Frame(fin, opcode, payload)


class AssemblerTests(unittest.TestCase):
    def test_single_text(self):
        self.assertEqual(Assembler().feed(data(OP_TEXT, "héllo".encode())), ("message", OP_TEXT, "héllo"))

    def test_single_binary(self):
        self.assertEqual(Assembler().feed(data(OP_BINARY, b"\x00\xff")), ("message", OP_BINARY, b"\x00\xff"))

    def test_fragments(self):
        asm = Assembler()
        self.assertIsNone(asm.feed(data(OP_TEXT, b"Hel", False)))
        self.assertIsNone(asm.feed(data(OP_CONTINUATION, b"l", False)))
        self.assertEqual(asm.feed(data(OP_CONTINUATION, b"o")), ("message", OP_TEXT, "Hello"))

    def test_utf8_character_split_between_fragments(self):
        raw = "é".encode()
        asm = Assembler()
        asm.feed(data(OP_TEXT, raw[:1], False))
        self.assertEqual(asm.feed(data(OP_CONTINUATION, raw[1:])), ("message", OP_TEXT, "é"))

    def test_control_frames_between_fragments(self):
        asm = Assembler()
        asm.feed(data(OP_TEXT, b"a", False))
        self.assertEqual(asm.feed(data(OP_PING, b"p")), ("ping", b"p"))
        self.assertEqual(asm.feed(data(OP_CONTINUATION, b"b")), ("message", OP_TEXT, "ab"))

    def test_pong(self):
        self.assertEqual(Assembler().feed(data(OP_PONG, b"x")), ("pong", b"x"))

    def test_close_event(self):
        self.assertEqual(Assembler().feed(data(OP_CLOSE, encode_close(1001, "away"))), ("close", 1001, "away"))

    def test_continuation_without_start(self):
        self.assertEqual(code_of(Assembler().feed, data(OP_CONTINUATION, b"x")), 1002)

    def test_new_message_inside_fragments(self):
        asm = Assembler()
        asm.feed(data(OP_TEXT, b"a", False))
        self.assertEqual(code_of(asm.feed, data(OP_TEXT, b"b")), 1002)

    def test_bad_utf8(self):
        self.assertEqual(code_of(Assembler().feed, data(OP_TEXT, b"\xff\xfe")), 1007)

    def test_bad_utf8_is_not_checked_for_binary(self):
        self.assertEqual(Assembler().feed(data(OP_BINARY, b"\xff\xfe"))[0], "message")

    def test_message_limit_over_fragments(self):
        asm = Assembler(max_message=10)
        asm.feed(data(OP_BINARY, b"a" * 6, False))
        self.assertEqual(code_of(asm.feed, data(OP_CONTINUATION, b"a" * 6)), 1009)

    def test_state_resets_after_message(self):
        asm = Assembler()
        asm.feed(data(OP_TEXT, b"a"))
        self.assertEqual(code_of(asm.feed, data(OP_CONTINUATION, b"x")), 1002)


def client_frame(opcode, payload, fin=True):
    return encode_frame(opcode, payload, fin, MASK)


def frames_of(raw):
    frames = []
    while raw:
        frame, used = decode_frame(raw, False)
        frames.append(frame)
        raw = raw[used:]
    return frames


class SessionTests(unittest.TestCase):
    def upgraded(self):
        session = EchoSession(max_message=1000)
        out = session.feed(REQUEST + b"\r\n\r\n")
        self.assertTrue(out.startswith(b"HTTP/1.1 101"))
        return session

    def test_handshake(self):
        session = EchoSession()
        self.assertEqual(session.feed(REQUEST[:20]), b"")
        out = session.feed(REQUEST[20:] + b"\r\n\r\n")
        self.assertEqual(out, handshake_response(KEY))
        self.assertFalse(session.closed)

    def test_bad_handshake_closes(self):
        session = EchoSession()
        out = session.feed(REQUEST.replace(b"Version: 13", b"Version: 8") + b"\r\n\r\n")
        self.assertTrue(out.startswith(b"HTTP/1.1 426"))
        self.assertIn(b"Sec-WebSocket-Version: 13", out)
        self.assertTrue(session.closed)

    def test_frame_in_same_read_as_handshake(self):
        session = EchoSession()
        out = session.feed(REQUEST + b"\r\n\r\n" + client_frame(OP_TEXT, b"hi"))
        head = handshake_response(KEY)
        self.assertEqual(out, head + encode_frame(OP_TEXT, b"hi"))

    def test_echo_text_and_binary(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_TEXT, "héllo".encode()) + client_frame(OP_BINARY, b"\x00\x01"))
        self.assertEqual(out, encode_frame(OP_TEXT, "héllo".encode()) + encode_frame(OP_BINARY, b"\x00\x01"))

    def test_server_frames_are_not_masked(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_TEXT, b"x"))
        self.assertEqual(out[1] & 0x80, 0)

    def test_byte_by_byte(self):
        session = self.upgraded()
        raw = client_frame(OP_TEXT, b"slow")
        out = b"".join(session.feed(raw[i:i + 1]) for i in range(len(raw)))
        self.assertEqual(out, encode_frame(OP_TEXT, b"slow"))

    def test_fragmented_message_is_echoed_whole(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_TEXT, b"Hel", False) + client_frame(OP_CONTINUATION, b"lo"))
        self.assertEqual(frames_of(out), [Frame(True, OP_TEXT, b"Hello")])

    def test_ping_gets_pong_with_same_payload(self):
        session = self.upgraded()
        self.assertEqual(frames_of(session.feed(client_frame(OP_PING, b"abc"))), [Frame(True, OP_PONG, b"abc")])

    def test_ping_in_fragmented_message(self):
        session = self.upgraded()
        raw = client_frame(OP_TEXT, b"a", False) + client_frame(OP_PING, b"p") + client_frame(OP_CONTINUATION, b"b")
        self.assertEqual(frames_of(session.feed(raw)), [Frame(True, OP_PONG, b"p"), Frame(True, OP_TEXT, b"ab")])

    def test_pong_gets_no_answer(self):
        self.assertEqual(self.upgraded().feed(client_frame(OP_PONG, b"x")), b"")

    def test_close_is_echoed(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_CLOSE, encode_close(1000, "bye")))
        self.assertEqual(frames_of(out), [Frame(True, OP_CLOSE, encode_close(1000))])
        self.assertTrue(session.closed)
        self.assertEqual(session.feed(client_frame(OP_TEXT, b"late")), b"")

    def test_close_without_status_is_echoed_empty(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_CLOSE, b""))
        self.assertEqual(frames_of(out), [Frame(True, OP_CLOSE, b"")])

    def test_unmasked_frame_closes_with_1002(self):
        session = self.upgraded()
        out = session.feed(encode_frame(OP_TEXT, b"x"))
        self.assertEqual(frames_of(out), [Frame(True, OP_CLOSE, encode_close(1002))])
        self.assertTrue(session.closed)

    def test_invalid_utf8_closes_with_1007(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_TEXT, b"\xff"))
        self.assertEqual(frames_of(out), [Frame(True, OP_CLOSE, encode_close(1007))])

    def test_big_message_closes_with_1009(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_BINARY, b"a" * 2000))
        self.assertEqual(frames_of(out), [Frame(True, OP_CLOSE, encode_close(1009))])

    def test_messages_before_an_error_are_still_answered(self):
        session = self.upgraded()
        out = session.feed(client_frame(OP_TEXT, b"ok") + encode_frame(OP_TEXT, b"bad"))
        self.assertEqual([f.opcode for f in frames_of(out)], [OP_TEXT, OP_CLOSE])


if __name__ == "__main__":
    unittest.main()
