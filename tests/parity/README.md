# Parity judge self-tests and tracker wiring

`scripts/parity_judge.py` compares a candidate executable or a recorded candidate
output map against `oracle/corpus/fixtures` and exits 0 on full match or 2 on the
first semantic mismatch. `--report PATH` writes the machine-readable verdict
(`schema`, `result`, `passed`, `total`, `categories`, `fixtures`, `failure`) so
the tracker/CI gate can record a verdict without parsing human output.

Run all planted-failure and happy-path checks with:

```sh
python3 scripts/parity_judge.py selftest
python3 tests/parity/selftest.py
python3 -m unittest discover -s tests/parity
```

The self-test fails when valid fixtures are refused and rejects planted wrong exit codes,
truncated TUI frames, reordered events, changed session bytes and changed
provider wire paths; it also rejects undocumented normalization rules and
checks the tracker report schemas.
