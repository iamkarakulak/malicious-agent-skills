#!/usr/bin/env python3
"""Rebuild the C2 address history stored in the stealer's Ethereum contract.

Reads the contract with eth_call at past blocks, one sample per day (7,200
blocks), then bisects every interval whose value changed. A value that was set
and reverted between two samples is missed, so the result is a lower bound.
Read-only. The decoded addresses are printed defanged and never contacted.

Usage: python3 scripts/contract_history.py [node URL] > data/contract-history.csv
"""
import csv
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone

RPC = sys.argv[1] if len(sys.argv) > 1 else "https://eth-mainnet.public.blastapi.io"  # needs archive access
CONTRACT = "0x999941b74F6bbc921D5174A5b29911562cd2D7CF"
SELECTOR = "0xc2fb26a6"  # domain()
KEY = bytes.fromhex("ef50ab47")  # XOR key published by JFrog
FIRST, LAST, STEP = 24534859, 26709646, 7200
BATCH = 20
HEADERS = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}


def rpc(calls):
    """Send [(method, params), ...] as JSON-RPC batches and return the results in order."""
    results = {}
    for start in range(0, len(calls), BATCH):
        pending = dict(enumerate(calls[start:start + BATCH], start))
        for attempt in range(7):
            body = json.dumps([
                {"jsonrpc": "2.0", "id": i, "method": m, "params": p} for i, (m, p) in pending.items()
            ]).encode()
            try:
                with urllib.request.urlopen(urllib.request.Request(RPC, body, HEADERS), timeout=8) as r:
                    answers = json.load(r)
            except OSError:
                answers = []
            for answer in answers if isinstance(answers, list) else []:
                if answer.get("result") and answer.get("id") in pending:
                    results[answer["id"]] = answer["result"]
                    del pending[answer["id"]]
            if not pending:
                break
            time.sleep(2**attempt)
        else:
            raise RuntimeError(f"no answer from node for {len(pending)} calls")
        time.sleep(0.5)  # stay under public rate limits
    return [results[i] for i in range(len(calls))]


def read(blocks):
    call = {"to": CONTRACT, "data": SELECTOR}
    return dict(zip(blocks, rpc([("eth_call", [call, hex(b)]) for b in blocks])))


def decode(value):
    raw = bytes.fromhex(value[2:])
    text = raw[64:64 + int.from_bytes(raw[32:64], "big")]
    if not all(31 < c < 127 for c in text):
        text = bytes(c ^ KEY[i % 4] for i, c in enumerate(text))
    return text.decode("latin-1").replace("http", "hxxp").replace(".", "[.]")


def find_changes(blocks):
    """Bisect every sampled interval whose ends differ, all intervals at once."""
    values = read(blocks)
    spans = [(a, b) for a, b in zip(blocks, blocks[1:]) if values[a] != values[b]]
    found = []
    while spans:
        found += [b for a, b in spans if b - a == 1]
        spans = [(a, b) for a, b in spans if b - a > 1]
        values.update(read([(a + b) // 2 for a, b in spans]))
        halves = [h for a, b in spans for h in ((a, (a + b) // 2), ((a + b) // 2, b))]
        spans = [(a, b) for a, b in halves if values[a] != values[b]]
    return [(b, values[b]) for b in [blocks[0], *sorted(found)]]


def main():
    rows = find_changes([*range(FIRST, LAST, STEP), LAST])
    headers = rpc([("eth_getBlockByNumber", [hex(b), False]) for b, _ in rows])
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["block", "time_utc", "value"])
    for (block, value), header in zip(rows, headers):
        when = datetime.fromtimestamp(int(header["timestamp"], 16), timezone.utc)
        out.writerow([block, when.strftime("%Y-%m-%dT%H:%MZ"), decode(value)])


if __name__ == "__main__":
    main()
