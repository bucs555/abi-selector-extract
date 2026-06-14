'''ABI parsing and Keccak-256 selector helpers.'''

from __future__ import annotations

from typing import Any, Iterable

MASK = (1 << 64) - 1

ROUND_CONSTANTS = (
    0x0000000000000001,
    0x0000000000008082,
    0x800000000000808A,
    0x8000000080008000,
    0x000000000000808B,
    0x0000000080000001,
    0x8000000080008081,
    0x8000000000008009,
    0x000000000000008A,
    0x0000000000000088,
    0x0000000080008009,
    0x000000008000000A,
    0x000000008000808B,
    0x800000000000008B,
    0x8000000000008089,
    0x8000000000008003,
    0x8000000000008002,
    0x8000000000000080,
    0x000000000000800A,
    0x800000008000000A,
    0x8000000080008081,
    0x8000000000008080,
    0x0000000080000001,
    0x8000000080008008,
)

ROTATIONS = (
    0, 1, 62, 28, 27,
    36, 44, 6, 55, 20,
    3, 10, 43, 25, 39,
    41, 45, 15, 21, 8,
    18, 2, 61, 56, 14,
)


def _rol(value: int, shift: int) -> int:
    shift %= 64
    return ((value << shift) | (value >> (64 - shift))) & MASK


def _keccak_f1600(state: list[int]) -> None:
    for rc in ROUND_CONSTANTS:
        c = [
            state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20]
            for x in range(5)
        ]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] ^= d[x]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rol(
                    state[x + 5 * y], ROTATIONS[x + 5 * y]
                )
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] = b[x + 5 * y] ^ (
                    (~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y]
                )
        state[0] ^= rc


def keccak_256(data: bytes) -> bytes:
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0)
    padded.append(0x80)
    state = [0] * 25
    for offset in range(0, len(padded), rate):
        block = padded[offset : offset + rate]
        for lane in range(rate // 8):
            state[lane] ^= int.from_bytes(block[lane * 8 : (lane + 1) * 8], 'little')
        _keccak_f1600(state)
    return b''.join(state[i].to_bytes(8, 'little') for i in range(4))


def _canonical_type(param: dict[str, Any]) -> str:
    typ = str(param.get('type', ''))
    if typ.startswith('tuple'):
        suffix = typ[5:]
        components = param.get('components') or []
        inner = ','.join(_canonical_type(component) for component in components)
        return f'({inner}){suffix}'
    aliases = {
        'uint': 'uint256',
        'int': 'int256',
        'fixed': 'fixed128x18',
        'ufixed': 'ufixed128x18',
    }
    return aliases.get(typ, typ)


def signature(entry: dict[str, Any]) -> str:
    name = str(entry.get('name', ''))
    inputs = entry.get('inputs') or []
    joined = ','.join(_canonical_type(param) for param in inputs)
    return name + '(' + joined + ')'


def selector(sig: str) -> str:
    return '0x' + keccak_256(sig.encode('utf-8'))[:4].hex()


def event_topic(sig: str) -> str:
    return '0x' + keccak_256(sig.encode('utf-8')).hex()


def extract_records(abi: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for entry in abi:
        if not isinstance(entry, dict):
            continue
        kind = entry.get('type')
        if kind not in {'function', 'event'}:
            continue
        sig = signature(entry)
        record: dict[str, Any] = {
            'kind': kind,
            'name': entry.get('name', ''),
            'signature': sig,
        }
        if kind == 'function':
            record['selector'] = selector(sig)
            record['topic'] = None
        else:
            record['selector'] = None
            record['topic'] = event_topic(sig)
            record['anonymous'] = bool(entry.get('anonymous', False))
        records.append(record)
    return records
