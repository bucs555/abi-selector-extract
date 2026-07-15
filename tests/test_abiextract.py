import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from abiextract.abi import event_topic, extract_records, keccak_256, selector, signature
from abiextract.cli import main
from abiextract.store import connect, fetch_records, save_records

ERC20_ABI = [
    {
        'type': 'function',
        'name': 'transfer',
        'inputs': [
            {'name': 'to', 'type': 'address'},
            {'name': 'amount', 'type': 'uint256'},
        ],
        'outputs': [{'name': '', 'type': 'bool'}],
    },
    {
        'type': 'function',
        'name': 'balanceOf',
        'inputs': [{'name': 'owner', 'type': 'address'}],
        'outputs': [{'name': '', 'type': 'uint256'}],
    },
    {
        'type': 'event',
        'name': 'Transfer',
        'inputs': [
            {'name': 'from', 'type': 'address', 'indexed': True},
            {'name': 'to', 'type': 'address', 'indexed': True},
            {'name': 'value', 'type': 'uint256', 'indexed': False},
        ],
        'anonymous': False,
    },
    {
        'type': 'event',
        'name': 'Approval',
        'inputs': [
            {'name': 'owner', 'type': 'address', 'indexed': True},
            {'name': 'spender', 'type': 'address', 'indexed': True},
            {'name': 'value', 'type': 'uint256', 'indexed': False},
        ],
        'anonymous': False,
    },
    {'type': 'constructor', 'inputs': []},
]


class KeccakTests(unittest.TestCase):
    def test_empty_keccak(self):
        self.assertEqual(
            keccak_256(b'').hex(),
            'c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470',
        )

    def test_transfer_selector(self):
        self.assertEqual(selector('transfer(address,uint256)'), '0xa9059cbb')

    def test_transfer_event_topic(self):
        self.assertEqual(
            event_topic('Transfer(address,address,uint256)'),
            '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',
        )


class AbiTests(unittest.TestCase):
    def test_extract_records(self):
        records = extract_records(ERC20_ABI)
        self.assertEqual(len(records), 4)
        functions = [record for record in records if record['kind'] == 'function']
        events = [record for record in records if record['kind'] == 'event']
        self.assertEqual(len(functions), 2)
        self.assertEqual(len(events), 2)
        self.assertEqual(functions[0]['selector'], '0xa9059cbb')

    def test_tuple_signature(self):
        entry = {
            'type': 'function',
            'name': 'submit',
            'inputs': [
                {
                    'type': 'tuple',
                    'components': [
                        {'type': 'uint256'},
                        {'type': 'address'},
                    ],
                },
                {
                    'type': 'tuple[]',
                    'components': [{'type': 'bytes32'}],
                },
            ],
        }
        self.assertEqual(signature(entry), 'submit((uint256,address),(bytes32)[])')


class CliTests(unittest.TestCase):
    def test_selectors_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'token.abi.json'
            path.write_text(json.dumps(ERC20_ABI), encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--selectors', '--json'])
        self.assertEqual(code, 0)
        records = json.loads(output.getvalue())
        self.assertEqual(len(records), 2)
        self.assertTrue(all(record['kind'] == 'function' for record in records))


class StoreTests(unittest.TestCase):
    def test_save_and_fetch(self):
        conn = connect(':memory:')
        try:
            records = extract_records(ERC20_ABI)
            self.assertEqual(save_records(conn, records, 'token.abi.json'), 4)
            events = fetch_records(conn, 'event')
            self.assertEqual(len(events), 2)
            self.assertEqual(events[0]['kind'], 'event')
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()
