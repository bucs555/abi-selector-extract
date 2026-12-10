import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from abiextract.cli import main

ABI = [
    {'type': 'function', 'name': 'ping', 'inputs': []},
    {'type': 'event', 'name': 'Pong', 'inputs': [{'name': 'value', 'type': 'uint256'}]},
]


class EventFilterTest(unittest.TestCase):
    def test_events_only_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sample.abi.json'
            path.write_text(json.dumps(ABI), encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--events', '--json'])
        self.assertEqual(code, 0)
        records = json.loads(output.getvalue())
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['kind'], 'event')
        self.assertEqual(records[0]['name'], 'Pong')
