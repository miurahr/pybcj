import random

import pytest

import bcj
from bcj import _bcjfilter

try:
    from bcj import _bcj
except ImportError:  # pragma: no-cover
    _bcj = None

FILTERS = ["BCJ", "ARM", "ARMT", "PPC", "Sparc", "IA64"]
# Bytes per instruction unit: a decoder can only finish the stream once fewer
# than this many bytes remain.
UNIT = {"BCJ": 5, "ARM": 4, "ARMT": 4, "PPC": 4, "Sparc": 4, "IA64": 16}
# Byte patterns that each converter rewrites, planted to make sure the
# conversion paths are exercised and not just pass-through.
PATTERN = {
    "BCJ": b"\xe8\x10\x00\x00\x00",
    "ARM": b"\x10\x00\x00\xeb",
    "ARMT": b"\x00\xf0\x00\xf8",
    "PPC": b"\x48\x00\x10\x01",
    "Sparc": b"\x40\x00\x00\x10",
    # IA64 bundle with template 0x10 and a br.call in slot 2
    "IA64": bytes.fromhex("1000000000000000000000000000a050"),
}

IMPLS = [pytest.param(_bcjfilter, id="python")]
if _bcj is not None:
    IMPLS.insert(0, pytest.param(_bcj, id="c"))


def make_data(name, length, seed):
    rnd = random.Random(seed)
    data = bytearray(rnd.getrandbits(8) for _ in range(length))
    pat = PATTERN[name]
    step = max(len(pat), 16)
    for i in range(0, length - len(pat) + 1, step):
        if rnd.random() < 0.5:
            data[i : i + len(pat)] = pat
    # put an instruction at the very end, the case lost on split input
    if length >= len(pat) and length % 16 == 0:
        data[-len(pat) :] = pat
    return bytes(data)


def encode(impl, name, data, chunk):
    enc = getattr(impl, name + "Encoder")()
    out = b"".join(enc.encode(data[i : i + chunk]) for i in range(0, len(data), chunk))
    return out + enc.flush()


def decode(impl, name, data, size, chunk):
    dec = getattr(impl, name + "Decoder")(size)
    out = b"".join(dec.decode(data[i : i + chunk]) for i in range(0, len(data), chunk))
    return out


def test_python_fallback_exports_everything():
    for name in FILTERS:
        assert hasattr(_bcjfilter, name + "Encoder")
        assert hasattr(_bcjfilter, name + "Decoder")


@pytest.mark.parametrize("impl", IMPLS)
@pytest.mark.parametrize("name", FILTERS)
def test_roundtrip_chunked(impl, name):
    unit = UNIT[name]
    lengths = sorted({n for k in (0, 1, 2, 3, 8) for n in (k * unit, k * unit + 1, k * unit + unit - 1)} | {1033, 4096})
    for length in lengths:
        data = make_data(name, length, length)
        expected = encode(impl, name, data, max(len(data), 1))
        for chunk in (1, 2, 3, unit - 1, unit, unit + 1, 100, max(len(data), 1)):
            chunk = max(chunk, 1)
            assert encode(impl, name, data, chunk) == expected, (length, chunk)
            assert decode(impl, name, expected, len(data), chunk) == data, (length, chunk)


@pytest.mark.parametrize("impl", IMPLS)
@pytest.mark.parametrize("name", FILTERS)
def test_decoder_returns_data_without_flush(impl, name):
    # Decoders finish on their own once the declared size is reached,
    # including for trailing bytes that do not form a full instruction.
    for extra in range(UNIT[name]):
        data = make_data(name, 64 + extra, extra)
        encoded = encode(impl, name, data, len(data))
        dec = getattr(impl, name + "Decoder")(len(data))
        assert dec.decode(encoded) == data
        assert dec.flush() == b""


@pytest.mark.parametrize("impl", IMPLS)
def test_ia64_trailing_bytes(impl):
    # IA64 used readAhead 4 and dropped 5..15 trailing bytes.
    for extra in range(16):
        data = make_data("IA64", 1024 + extra, extra)
        encoded = encode(impl, "IA64", data, len(data))
        dec = impl.IA64Decoder(len(data))
        assert dec.decode(encoded) == data


@pytest.mark.parametrize("impl", IMPLS)
@pytest.mark.parametrize("name", FILTERS)
def test_flush_twice_and_reuse(impl, name):
    # flush() used to free the buffer without resetting it: a second flush()
    # or an encode() after flush() was a use-after-free and double free.
    enc = getattr(impl, name + "Encoder")()
    out = enc.encode(b"\xe8" + b"A" * 30 + b"\xeb\x00")
    out += enc.flush()
    assert len(out) == 33
    assert enc.flush() == b""
    assert enc.flush() == b""
    out = enc.encode(b"B" * 7)
    out += enc.flush()
    assert len(out) == 7
    assert enc.flush() == b""

    dec = getattr(impl, name + "Decoder")(1000)
    assert dec.decode(b"C" * 3) == b""
    assert dec.flush() == b"C" * 3
    assert dec.flush() == b""
    dec.decode(b"D" * 40)
    dec.flush()
    assert dec.flush() == b""


@pytest.mark.skipif(_bcj is None, reason="C extension not available")
def test_flush_partial_unit_c_and_python_agree():
    # flush() hands out an incomplete unit: the stream position must move past
    # it, so that both implementations continue in the same way.
    for tail in range(5):
        outputs = []
        for impl in (_bcj, _bcjfilter):
            enc = impl.BCJEncoder()
            out = enc.encode(b"\x90" * tail) + enc.flush()
            out += enc.encode(PATTERN["BCJ"] + b"\x90" * 4) + enc.flush()
            outputs.append(out)
        assert outputs[0] == outputs[1], tail
    for impl in (_bcj, _bcjfilter):
        dec = impl.ARMDecoder(10)
        assert dec.decode(b"abc") == b""
        assert dec.flush() == b"abc"
        # the declared size is reached, so nothing may be held back
        assert dec.decode(b"1234567") == b"1234567"


@pytest.mark.skipif(_bcj is None, reason="C extension not available")
@pytest.mark.parametrize("name", FILTERS)
def test_reuse_after_partial_flush_c_and_python_agree(name):
    # After flush() hands out a partial unit, the stream position is no longer
    # a multiple of the unit size. Both implementations must convert the
    # following data in the same way.
    pat = PATTERN[name]
    for tail in range(1, UNIT[name]):
        for chunk in (1, 3, 64):
            data = b"\x00" * tail + (b"\x00" * 3 + pat) * 8
            outputs = []
            for impl in (_bcj, _bcjfilter):
                enc = getattr(impl, name + "Encoder")()
                out = enc.encode(data[:tail]) + enc.flush()
                for i in range(tail, len(data), chunk):
                    out += enc.encode(data[i : i + chunk])
                out += enc.flush()
                dec = getattr(impl, name + "Decoder")(len(data))
                back = dec.decode(out[:tail]) + dec.flush()
                for i in range(tail, len(out), chunk):
                    back += dec.decode(out[i : i + chunk])
                outputs.append((out, back))
            assert outputs[0] == outputs[1], (tail, chunk)


@pytest.mark.skipif(_bcj is None, reason="C extension not available")
@pytest.mark.parametrize("name", FILTERS)
def test_c_and_python_agree(name):
    for length in (0, 15, 17, 1000, 4099):
        data = make_data(name, length, 7)
        c_out = encode(_bcj, name, data, 97)
        assert c_out == encode(_bcjfilter, name, data, 97)
        if length >= 1000:
            assert c_out != data  # the conversion did something
        assert decode(_bcjfilter, name, c_out, len(data), 89) == data


def test_public_api_has_decoder_flush():
    for name in FILTERS:
        assert callable(getattr(getattr(bcj, name + "Decoder"), "flush"))
