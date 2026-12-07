"""Read big-endian length-prefixed printer log records from a binary capture."""

import argparse
import json
from pathlib import Path
import sys


def read_exact(stream, amount, chunk_size):
    """Collect at most the requested amount while respecting short reads."""
    output = bytearray()
    while len(output) < amount:
        part = stream.read(min(chunk_size, amount - len(output)))
        if not part:
            break
        output.extend(part)
    return output


def frames(stream, maximum, chunk_size):
    """Yield complete payloads and identify invalid frame boundaries."""
    offset, number = 0, 1
    while header := read_exact(stream, 2, chunk_size):
        prefix = f"frame {number} at byte {offset}"
        if len(header) != 2:
            raise ValueError(f"{prefix}: incomplete header")
        size = int.from_bytes(header, "big")
        if size > maximum:
            raise ValueError(f"{prefix}: length {size} exceeds limit {maximum}")
        payload = read_exact(stream, size, chunk_size)
        if len(payload) != size:
            raise ValueError(f"{prefix}: incomplete body ({len(payload)} of {size} bytes)")
        yield {"frame": number, "payload_hex": payload.hex()}
        offset += 2 + size
        number += 1


def main():
    """Emit complete frames as JSON lines and return a failing status on corruption."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--chunk-size", type=int, default=8192)
    parser.add_argument("--max-frame", type=int, default=4096)
    args = parser.parse_args()
    if args.chunk_size <= 0 or not 0 <= args.max_frame <= 65535:
        parser.error("chunk size must be positive and frame limit must be within 0..65535")
    try:
        with args.capture.open("rb", buffering=0) as stream:
            for frame in frames(stream, args.max_frame, args.chunk_size):
                print(json.dumps(frame), flush=True)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
