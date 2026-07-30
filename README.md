# abi-selector-extract

`abi-selector-extract` reads an Ethereum ABI JSON array and prints function selectors, event topic hashes, or both. It can also write the extracted rows to SQLite for later lookup.

## Quick start

Install the package, then run it against an ABI file:

```sh
python -m pip install .
abiextract token.abi.json --selectors
```

Sample output:

```text
function 0xa9059cbb transfer(address,uint256)
function 0x70a08231 balanceOf(address)
```

Show event topics instead:

```sh
abiextract token.abi.json --events
```

```text
event    0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef Transfer(address,address,uint256)
```

## How it works

- The ABI is loaded with `json` and each `function` or `event` entry is canonicalized.
- Tuple components are expanded recursively, including tuple arrays.
- Function selectors use the first four bytes of Keccak-256 over the canonical signature.
- Event topics use the full Keccak-256 hash of the canonical event signature.
- The implementation is pure Python and uses only the standard library.

## Options

| Option | Purpose |
| --- | --- |
| `abi_file` | Path to a JSON array of ABI entries. |
| `--selectors` | Print function selectors only. |
| `--events` | Print event topics only. |
| `--json` | Emit records as JSON. |
| `--db PATH` | Store results in a SQLite database. |
| `--source NAME` | Source label used when writing to SQLite. |

If neither `--selectors` nor `--events` is supplied, both kinds are printed. Passing both flags also prints both kinds.

## SQLite output

`--db` creates a table named `abi_signatures`. Rows are unique by `(source, kind, signature)`, so re-running the same ABI updates existing entries instead of duplicating them.

```sh
abiextract token.abi.json --db abi.sqlite3 --source token-v1
sqlite3 abi.sqlite3 'select kind, selector, topic, signature from abi_signatures'
```

## Development and tests

```sh
python -m unittest discover -s tests -v
python -m py_compile abiextract/*.py
```

## Limitations

The tool hashes signatures exactly as supplied by the ABI after canonicalizing tuple types. It does not fetch ABIs from a chain, resolve proxy implementations, or validate contract bytecode. See `LICENSE` for the license terms.
