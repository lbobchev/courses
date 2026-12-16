import unittest

from h2codec import (
    ACK,
    COMPRESSION_ERROR,
    DATA,
    END_HEADERS,
    END_STREAM,
    FLOW_CONTROL_ERROR,
    FRAME_SIZE_ERROR,
    HEADERS,
    PADDED,
    PRIORITY_FLAG,
    PROTOCOL_ERROR,
    SETTINGS,
    SETTINGS_ENABLE_PUSH,
    SETTINGS_INITIAL_WINDOW_SIZE,
    SETTINGS_MAX_FRAME_SIZE,
    STATIC_TABLE,
    WINDOW_UPDATE,
    FlowWindow,
    Frame,
    H2Error,
    HpackDecoder,
    data_payload,
    decode_frame,
    decode_integer,
    decode_varint,
    encode_frame,
    encode_integer,
    encode_settings,
    encode_varint,
    encode_window_update,
    headers_fragment,
    parse_settings,
    parse_window_update,
)


def code_of(func, *args):
    try:
        func(*args)
    except H2Error as error:
        return error.code
    return None


class FrameTests(unittest.TestCase):
    def test_encode_known_bytes(self):
        raw = encode_frame(DATA, END_STREAM, 1, b"abc")
        self.assertEqual(raw, bytes.fromhex("000003 00 01 00000001 616263".replace(" ", "")))

    def test_decode_round_trip(self):
        raw = encode_frame(HEADERS, END_HEADERS, 7, b"xyz")
        frame, used = decode_frame(raw)
        self.assertEqual((frame, used), (Frame(HEADERS, END_HEADERS, 7, b"xyz"), len(raw)))

    def test_empty_payload(self):
        frame, used = decode_frame(encode_frame(SETTINGS, ACK, 0))
        self.assertEqual((frame.payload, used), (b"", 9))

    def test_incomplete_at_every_cut(self):
        raw = encode_frame(DATA, 0, 3, b"hello")
        for cut in range(len(raw)):
            self.assertIsNone(decode_frame(raw[:cut]), cut)

    def test_reserved_bit_is_ignored_on_decode(self):
        raw = bytearray(encode_frame(DATA, 0, 5, b"x"))
        raw[5] |= 0x80
        self.assertEqual(decode_frame(bytes(raw))[0].stream_id, 5)

    def test_next_frame_stays_in_buffer(self):
        one = encode_frame(DATA, 0, 1, b"a")
        two = encode_frame(DATA, 0, 3, b"b")
        frame, used = decode_frame(one + two)
        self.assertEqual(used, len(one))
        self.assertEqual(decode_frame((one + two)[used:])[0].payload, b"b")

    def test_length_over_limit(self):
        header = (16385).to_bytes(3, "big") + b"\x00\x00\x00\x00\x00\x01"
        self.assertEqual(code_of(decode_frame, header), FRAME_SIZE_ERROR)

    def test_custom_limit(self):
        raw = encode_frame(DATA, 0, 1, b"a" * 100)
        self.assertEqual(code_of(decode_frame, raw, 50), FRAME_SIZE_ERROR)
        self.assertIsNotNone(decode_frame(raw, 100))

    def test_encode_rejects_big_stream_id(self):
        self.assertEqual(code_of(encode_frame, DATA, 0, 2**31, b""), PROTOCOL_ERROR)

    def test_max_length_field(self):
        raw = encode_frame(DATA, 0, 1, b"a" * 70000)
        self.assertEqual(raw[:3], (70000).to_bytes(3, "big"))
        self.assertEqual(decode_frame(raw, 2**24 - 1)[0].payload, b"a" * 70000)


class SettingsTests(unittest.TestCase):
    def test_encode(self):
        raw = encode_settings([(SETTINGS_MAX_FRAME_SIZE, 32768), (SETTINGS_ENABLE_PUSH, 0)])
        self.assertEqual(raw, bytes.fromhex("00000c 04 00 00000000 0005 00008000 0002 00000000".replace(" ", "")))

    def test_ack(self):
        raw = encode_settings([], ack=True)
        self.assertEqual(raw, bytes.fromhex("000000040100000000"))

    def test_round_trip(self):
        pairs = [(1, 4096), (3, 100), (4, 65535)]
        frame, _ = decode_frame(encode_settings(pairs))
        self.assertEqual(parse_settings(frame), pairs)

    def test_ack_must_be_empty(self):
        frame = Frame(SETTINGS, ACK, 0, b"\x00" * 6)
        self.assertEqual(code_of(parse_settings, frame), FRAME_SIZE_ERROR)

    def test_length_not_multiple_of_six(self):
        self.assertEqual(code_of(parse_settings, Frame(SETTINGS, 0, 0, b"\x00" * 7)), FRAME_SIZE_ERROR)

    def test_must_be_on_stream_zero(self):
        self.assertEqual(code_of(parse_settings, Frame(SETTINGS, 0, 1, b"")), PROTOCOL_ERROR)

    def test_enable_push_values(self):
        frame, _ = decode_frame(encode_settings([(SETTINGS_ENABLE_PUSH, 2)]))
        self.assertEqual(code_of(parse_settings, frame), PROTOCOL_ERROR)

    def test_window_size_limit(self):
        ok, _ = decode_frame(encode_settings([(SETTINGS_INITIAL_WINDOW_SIZE, 2**31 - 1)]))
        bad, _ = decode_frame(encode_settings([(SETTINGS_INITIAL_WINDOW_SIZE, 2**31)]))
        self.assertEqual(parse_settings(ok), [(4, 2**31 - 1)])
        self.assertEqual(code_of(parse_settings, bad), FLOW_CONTROL_ERROR)

    def test_max_frame_size_range(self):
        low, _ = decode_frame(encode_settings([(SETTINGS_MAX_FRAME_SIZE, 16383)]))
        high, _ = decode_frame(encode_settings([(SETTINGS_MAX_FRAME_SIZE, 2**24)]))
        self.assertEqual(code_of(parse_settings, low), PROTOCOL_ERROR)
        self.assertEqual(code_of(parse_settings, high), PROTOCOL_ERROR)

    def test_unknown_setting_is_kept(self):
        frame, _ = decode_frame(encode_settings([(0x99, 5)]))
        self.assertEqual(parse_settings(frame), [(0x99, 5)])


class WindowTests(unittest.TestCase):
    def test_encode_window_update(self):
        self.assertEqual(encode_window_update(3, 1000), bytes.fromhex("000004 08 00 00000003 000003e8".replace(" ", "")))

    def test_parse(self):
        frame, _ = decode_frame(encode_window_update(0, 65535))
        self.assertEqual(parse_window_update(frame), 65535)

    def test_zero_increment(self):
        frame = Frame(WINDOW_UPDATE, 0, 1, b"\x00\x00\x00\x00")
        self.assertEqual(code_of(parse_window_update, frame), PROTOCOL_ERROR)

    def test_bad_length(self):
        self.assertEqual(code_of(parse_window_update, Frame(WINDOW_UPDATE, 0, 1, b"\x00\x00\x01")), FRAME_SIZE_ERROR)

    def test_reserved_bit_ignored(self):
        frame = Frame(WINDOW_UPDATE, 0, 1, b"\x80\x00\x00\x05")
        self.assertEqual(parse_window_update(frame), 5)

    def test_flow_window_consume_and_credit(self):
        window = FlowWindow(100)
        window.consume(60)
        self.assertEqual(window.available, 40)
        window.credit(10)
        self.assertEqual(window.available, 50)

    def test_flow_window_cannot_go_below_zero(self):
        window = FlowWindow(10)
        window.consume(10)
        self.assertEqual(code_of(window.consume, 1), FLOW_CONTROL_ERROR)
        self.assertEqual(window.available, 0)

    def test_flow_window_overflow(self):
        window = FlowWindow(2**31 - 10)
        self.assertEqual(code_of(window.credit, 11), FLOW_CONTROL_ERROR)
        window.credit(9)
        self.assertEqual(window.available, 2**31 - 1)

    def test_default_window(self):
        self.assertEqual(FlowWindow().available, 65535)

    def test_window_can_go_negative_only_by_settings_not_by_consume(self):
        window = FlowWindow(5)
        self.assertEqual(code_of(window.consume, 6), FLOW_CONTROL_ERROR)


class PayloadTests(unittest.TestCase):
    def test_plain_data(self):
        self.assertEqual(data_payload(Frame(DATA, 0, 1, b"abc")), b"abc")

    def test_padded_data(self):
        frame = Frame(DATA, PADDED, 1, b"\x03abc\x00\x00\x00")
        self.assertEqual(data_payload(frame), b"abc")

    def test_pad_length_zero(self):
        self.assertEqual(data_payload(Frame(DATA, PADDED, 1, b"\x00abc")), b"abc")

    def test_pad_too_long(self):
        self.assertEqual(code_of(data_payload, Frame(DATA, PADDED, 1, b"\x04abc")), PROTOCOL_ERROR)

    def test_padded_flag_without_bytes(self):
        self.assertEqual(code_of(data_payload, Frame(DATA, PADDED, 1, b"")), FRAME_SIZE_ERROR)

    def test_data_on_stream_zero(self):
        self.assertEqual(code_of(data_payload, Frame(DATA, 0, 0, b"abc")), PROTOCOL_ERROR)

    def test_headers_plain(self):
        self.assertEqual(headers_fragment(Frame(HEADERS, END_HEADERS, 1, b"\x82")), b"\x82")

    def test_headers_with_priority(self):
        frame = Frame(HEADERS, PRIORITY_FLAG, 1, b"\x00\x00\x00\x00\x0f\x82")
        self.assertEqual(headers_fragment(frame), b"\x82")

    def test_headers_with_padding_and_priority(self):
        frame = Frame(HEADERS, PADDED | PRIORITY_FLAG, 1, b"\x02\x00\x00\x00\x00\x0f\x82\x00\x00")
        self.assertEqual(headers_fragment(frame), b"\x82")

    def test_headers_short_priority(self):
        self.assertEqual(code_of(headers_fragment, Frame(HEADERS, PRIORITY_FLAG, 1, b"\x00\x00")), FRAME_SIZE_ERROR)

    def test_headers_on_stream_zero(self):
        self.assertEqual(code_of(headers_fragment, Frame(HEADERS, 0, 0, b"\x82")), PROTOCOL_ERROR)


class HpackIntegerTests(unittest.TestCase):
    def test_rfc_c1_1_ten_in_five_bits(self):
        self.assertEqual(encode_integer(10, 5), b"\x0a")
        self.assertEqual(decode_integer(b"\x0a", 0, 5), (10, 1))

    def test_rfc_c1_2_1337_in_five_bits(self):
        self.assertEqual(encode_integer(1337, 5), bytes.fromhex("1f9a0a"))
        self.assertEqual(decode_integer(bytes.fromhex("1f9a0a"), 0, 5), (1337, 3))

    def test_rfc_c1_3_42_at_octet_boundary(self):
        self.assertEqual(encode_integer(42, 8), b"\x2a")
        self.assertEqual(decode_integer(b"\x2a", 0, 8), (42, 1))

    def test_flags_keep_high_bits(self):
        self.assertEqual(encode_integer(2, 7, 0x80), b"\x82")
        self.assertEqual(decode_integer(b"\x82", 0, 7), (2, 1))

    def test_value_equal_to_prefix_max(self):
        self.assertEqual(encode_integer(31, 5), b"\x1f\x00")
        self.assertEqual(decode_integer(b"\x1f\x00", 0, 5), (31, 2))

    def test_start_position(self):
        self.assertEqual(decode_integer(b"\xff\x1f\x9a\x0a\x55", 1, 5), (1337, 4))

    def test_round_trip_many(self):
        for prefix in range(1, 9):
            for value in (0, 1, 126, 127, 128, 255, 256, 16383, 16384, 2**20, 2**28):
                raw = encode_integer(value, prefix)
                self.assertEqual(decode_integer(raw, 0, prefix), (value, len(raw)), (prefix, value))

    def test_truncated(self):
        self.assertEqual(code_of(decode_integer, b"\x1f\x9a", 0, 5), COMPRESSION_ERROR)
        self.assertEqual(code_of(decode_integer, b"", 0, 5), COMPRESSION_ERROR)

    def test_endless_continuation_is_rejected(self):
        self.assertEqual(code_of(decode_integer, b"\x1f" + b"\xff" * 20, 0, 5), COMPRESSION_ERROR)


def literal(name, value):
    return bytes([len(name)]) + name.encode() + bytes([len(value)]) + value.encode()


class HpackDecoderTests(unittest.TestCase):
    def test_static_table_shape(self):
        self.assertEqual(len(STATIC_TABLE), 61)
        self.assertEqual(STATIC_TABLE[1], (":method", "GET"))
        self.assertEqual(STATIC_TABLE[60], ("www-authenticate", ""))

    def test_indexed_static(self):
        self.assertEqual(HpackDecoder().decode(bytes.fromhex("828684")), [(":method", "GET"), (":scheme", "http"), (":path", "/")])

    def test_index_zero_is_error(self):
        self.assertEqual(code_of(HpackDecoder().decode, b"\x80"), COMPRESSION_ERROR)

    def test_index_out_of_range(self):
        self.assertEqual(code_of(HpackDecoder().decode, b"\xbe"), COMPRESSION_ERROR)

    def test_rfc_c3_requests_without_huffman(self):
        decoder = HpackDecoder()
        first = decoder.decode(bytes.fromhex("828684410f7777772e6578616d706c652e636f6d"))
        self.assertEqual(first, [(":method", "GET"), (":scheme", "http"), (":path", "/"), (":authority", "www.example.com")])
        self.assertEqual(decoder.table_size, 57)
        second = decoder.decode(bytes.fromhex("828684be58086e6f2d6361636865"))
        self.assertEqual(second[3:], [(":authority", "www.example.com"), ("cache-control", "no-cache")])
        self.assertEqual(decoder.table_size, 110)
        third = decoder.decode(bytes.fromhex("828785bf400a637573746f6d2d6b65790c637573746f6d2d76616c7565"))
        self.assertEqual(
            third,
            [
                (":method", "GET"),
                (":scheme", "https"),
                (":path", "/index.html"),
                (":authority", "www.example.com"),
                ("custom-key", "custom-value"),
            ],
        )
        self.assertEqual(decoder.table_size, 164)
        self.assertEqual(decoder.entries[0], ("custom-key", "custom-value"))

    def test_literal_without_indexing_leaves_table_alone(self):
        decoder = HpackDecoder()
        block = b"\x04" + bytes([4]) + b"/abc"
        self.assertEqual(decoder.decode(block), [(":path", "/abc")])
        self.assertEqual(decoder.table_size, 0)

    def test_literal_never_indexed_new_name(self):
        decoder = HpackDecoder()
        block = b"\x10" + literal("password", "s3cret")
        self.assertEqual(decoder.decode(block), [("password", "s3cret")])
        self.assertEqual(decoder.entries, [])

    def test_incremental_new_name(self):
        decoder = HpackDecoder()
        block = b"\x40" + literal("x-a", "1")
        self.assertEqual(decoder.decode(block), [("x-a", "1")])
        self.assertEqual(decoder.entries, [("x-a", "1")])
        self.assertEqual(decoder.decode(b"\xbe"), [("x-a", "1")])

    def test_newest_entry_has_lowest_index(self):
        decoder = HpackDecoder()
        decoder.decode(b"\x40" + literal("a", "1") + b"\x40" + literal("b", "2"))
        self.assertEqual(decoder.decode(b"\xbe\xbf"), [("b", "2"), ("a", "1")])

    def test_eviction_when_table_is_full(self):
        decoder = HpackDecoder(100)
        decoder.decode(bytes.fromhex("410f7777772e6578616d706c652e636f6d"))
        decoder.decode(bytes.fromhex("58086e6f2d6361636865"))
        self.assertEqual(decoder.entries, [("cache-control", "no-cache")])
        self.assertEqual(decoder.table_size, 53)

    def test_entry_bigger_than_table_empties_it(self):
        decoder = HpackDecoder(60)
        decoder.decode(b"\x40" + literal("a", "1"))
        self.assertEqual(len(decoder.entries), 1)
        decoder.decode(b"\x40" + literal("long-name", "x" * 60))
        self.assertEqual((decoder.entries, decoder.table_size), ([], 0))

    def test_size_update_to_zero_clears(self):
        decoder = HpackDecoder()
        decoder.decode(b"\x40" + literal("a", "1"))
        decoder.decode(b"\x20")
        self.assertEqual((decoder.entries, decoder.table_size), ([], 0))

    def test_size_update_applies_to_later_entries(self):
        decoder = HpackDecoder()
        decoder.decode(b"\x20\x40" + literal("a", "1"))
        self.assertEqual(decoder.entries, [])

    def test_size_update_above_limit(self):
        self.assertEqual(code_of(HpackDecoder(100).decode, encode_integer(101, 5, 0x20)), COMPRESSION_ERROR)

    def test_size_update_after_header(self):
        self.assertEqual(code_of(HpackDecoder().decode, b"\x82\x20"), COMPRESSION_ERROR)

    def test_huffman_string_is_refused(self):
        self.assertEqual(code_of(HpackDecoder().decode, b"\x40\x81\x00\x01a"), COMPRESSION_ERROR)

    def test_truncated_string(self):
        self.assertEqual(code_of(HpackDecoder().decode, b"\x40\x05ab"), COMPRESSION_ERROR)

    def test_empty_block(self):
        self.assertEqual(HpackDecoder().decode(b""), [])

    def test_long_value_uses_multi_byte_length(self):
        value = "v" * 200
        block = b"\x40\x01n" + encode_integer(200, 7) + value.encode()
        self.assertEqual(HpackDecoder().decode(block), [("n", value)])


class VarintTests(unittest.TestCase):
    CASES = [
        (37, "25"),
        (15293, "7bbd"),
        (494878333, "9d7f3e7d"),
        (151288809941952652, "c2197c5eff14e88c"),
        (0, "00"),
        (63, "3f"),
        (64, "4040"),
        (16383, "7fff"),
        (16384, "80004000"),
        (2**30 - 1, "bfffffff"),
        (2**30, "c000000040000000"),
        (2**62 - 1, "ffffffffffffffff"),
    ]

    def test_encode(self):
        for value, hexa in self.CASES:
            self.assertEqual(encode_varint(value).hex(), hexa, value)

    def test_decode(self):
        for value, hexa in self.CASES:
            self.assertEqual(decode_varint(bytes.fromhex(hexa)), (value, len(hexa) // 2), value)

    def test_non_minimal_encoding_decodes(self):
        self.assertEqual(decode_varint(bytes.fromhex("4025")), (37, 2))
        self.assertEqual(decode_varint(bytes.fromhex("80000025")), (37, 4))

    def test_incomplete(self):
        self.assertIsNone(decode_varint(b""))
        self.assertIsNone(decode_varint(bytes.fromhex("9d7f3e")))

    def test_position(self):
        self.assertEqual(decode_varint(b"\xff" + bytes.fromhex("7bbd") + b"\x01", 1), (15293, 3))

    def test_out_of_range(self):
        self.assertRaises(ValueError, encode_varint, 2**62)
        self.assertRaises(ValueError, encode_varint, -1)


if __name__ == "__main__":
    unittest.main()
