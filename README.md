# Printer Log Frame Reader

A printer technician reads two synthetic log records from a binary capture. Complete records are emitted even when the file ends in the middle of a later record.

[Run and verify the demo](#run-and-verify-the-demo).

## Run and verify the demo

Use CPython 3.12.x and a POSIX shell with `mktemp` and `diff`. Verified on Linux with CPython 3.12.3. In a Bash shell, start in the repository root.
The zipapp is installed as an executable in a temporary directory, and the
demo calls it from that directory.

```bash
set -euo pipefail
project=$(pwd)
demo_dir=$(mktemp -d)
trap 'rm -rf -- "$demo_dir"' EXIT
tool="$demo_dir/printer-log-frame-reader"
python3.12 -B -m zipapp src -p '/usr/bin/env python3.12' -o "$tool"
cd "$demo_dir"
printf '\000\003abc\000\002de' > complete.bin
"$tool" complete.bin --chunk-size 1 | diff -u "$project/examples/expected.jsonl" -
printf '\000\004x' >> complete.bin
if "$tool" complete.bin --chunk-size 1 > partial.jsonl 2> error.txt; then exit 1; else test "$?" -eq 1; fi
diff -u "$project/examples/expected.jsonl" partial.jsonl
grep -F 'frame 3 at byte 9: incomplete body' error.txt
cd "$project"
python3.12 -B -m unittest discover -s tests -v
```

Both complete records appear in order. The truncated third frame returns exit code 1 and identifies frame 3 and its byte offset.

## Why the length is checked before reading the body

Assuming a read equals a frame loses data at chunk boundaries. The [reader](src/__main__.py) accumulates a bounded header, validates its payload length, and only then reads the payload. Zero-length frames are allowed. The byte offset is zero-based. The [tests](tests/test_cli.py) verify the complete-record prefix, partial headers and bodies, and an oversized length with no body.
