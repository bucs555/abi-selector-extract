'''Command-line interface for ABI selector extraction.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .abi import extract_records
from .store import connect, save_records


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='abiextract',
        description='Extract selectors and event topics from ABI JSON.',
    )
    parser.add_argument('abi_file', type=Path, help='Path to an ABI JSON array')
    parser.add_argument('--selectors', action='store_true', help='Show function selectors only')
    parser.add_argument('--events', action='store_true', help='Show event topics only')
    parser.add_argument('--json', action='store_true', help='Emit JSON instead of text')
    parser.add_argument('--db', type=Path, help='Persist results in this SQLite database')
    parser.add_argument('--source', help='Source label stored in SQLite')
    return parser


def load_abi(path: Path) -> list[dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f'cannot read ABI JSON: {exc}') from exc
    if not isinstance(data, list):
        raise ValueError('ABI JSON must be an array')
    return [item for item in data if isinstance(item, dict)]


def filter_records(records, selectors: bool, events: bool):
    if selectors and not events:
        return [record for record in records if record['kind'] == 'function']
    if events and not selectors:
        return [record for record in records if record['kind'] == 'event']
    return records


def format_text(records) -> str:
    lines = []
    for record in records:
        marker = record.get('selector') or record.get('topic') or ''
        kind = record['kind']
        signature_text = record['signature']
        lines.append(f'{kind:8} {marker} {signature_text}')
    return '\n'.join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        abi = load_abi(args.abi_file)
        records = filter_records(extract_records(abi), args.selectors, args.events)
    except ValueError as exc:
        print(f'abiextract: {exc}', file=sys.stderr)
        return 2
    if args.db:
        conn = connect(args.db)
        try:
            save_records(conn, records, args.source or args.abi_file.name)
        finally:
            conn.close()
    if args.json:
        print(json.dumps(records, indent=2, sort_keys=True))
    elif records:
        print(format_text(records))
    else:
        print('no matching ABI entries', file=sys.stderr)
    return 0
