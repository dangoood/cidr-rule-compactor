#!/usr/bin/env python3
"""Compact proxy routing rule lists: merge CIDRs, drop redundant domains.

Reads plain-text rule lists (one rule per line) from files or stdin and
writes a smaller, equivalent list. Supported line forms:

    10.0.0.0/8            IPv4 / IPv6 CIDR
    192.0.2.1             bare IP (treated as /32 or /128)
    example.com           domain suffix rule
    +.example.com         domain suffix rule (Clash-style prefix)
    DOMAIN-SUFFIX,example.com   Clash classical rule
    IP-CIDR,10.0.0.0/8,no-resolve
    # comment / ; comment

Redundancy removed:
  * duplicate lines
  * CIDRs fully covered by a wider CIDR, and adjacent CIDRs that
    collapse into one (via ipaddress.collapse_addresses)
  * domain suffixes already covered by a parent suffix
    (sub.example.com is redundant next to example.com)

Zero dependencies; Python 3.9+.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys


def parse_line(raw: str):
    """Return ('net', network) | ('domain', suffix) | None for a line."""
    line = raw.strip()
    if not line or line[0] in "#;":
        return None
    # Strip inline comments.
    for marker in (" #", " ;", "\t#"):
        if marker in line:
            line = line.split(marker, 1)[0].strip()
    upper = line.upper()
    if upper.startswith(("DOMAIN-SUFFIX,", "DOMAIN,")):
        line = line.split(",", 1)[1].split(",", 1)[0].strip()
    elif upper.startswith(("IP-CIDR,", "IP-CIDR6,")):
        line = line.split(",", 1)[1].split(",", 1)[0].strip()
    if line.startswith("+."):
        line = line[2:]
    line = line.strip().strip("'\"").rstrip(".")
    if not line:
        return None
    try:
        return ("net", ipaddress.ip_network(line, strict=False))
    except ValueError:
        pass
    host = line.lower()
    if all(c.isalnum() or c in "-._*" for c in host) and "." in host:
        return ("domain", host.lstrip("*."))
    return None


def compact_domains(domains: set[str]) -> list[str]:
    """Drop suffixes covered by a shorter parent suffix in the set."""
    kept = []
    for domain in sorted(domains, key=lambda d: (d.count("."), d)):
        labels = domain.split(".")
        parents = {".".join(labels[i:]) for i in range(1, len(labels))}
        if parents.isdisjoint(domains):
            kept.append(domain)
    return sorted(kept)


def compact_networks(networks) -> list:
    v4 = [n for n in networks if n.version == 4]
    v6 = [n for n in networks if n.version == 6]
    merged = list(ipaddress.collapse_addresses(v4))
    merged += list(ipaddress.collapse_addresses(v6))
    return sorted(merged, key=lambda n: (n.version, int(n.network_address), n.prefixlen))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Merge and de-duplicate CIDR + domain-suffix rule lists."
    )
    parser.add_argument("files", nargs="*", help="input files (default: stdin)")
    parser.add_argument("-o", "--output", help="write rules here instead of stdout")
    parser.add_argument(
        "--format",
        choices=("plain", "clash"),
        default="plain",
        help="plain: one rule per line; clash: classical DOMAIN-SUFFIX/IP-CIDR lines",
    )
    parser.add_argument("--stats", action="store_true", help="print JSON stats to stderr")
    args = parser.parse_args(argv)

    networks, domains, seen, skipped = set(), set(), 0, 0
    sources = args.files or ["-"]
    for path in sources:
        stream = sys.stdin if path == "-" else open(path, encoding="utf-8", errors="replace")
        try:
            for raw in stream:
                if not raw.strip() or raw.strip()[0] in "#;":
                    continue
                seen += 1
                parsed = parse_line(raw)
                if parsed is None:
                    skipped += 1
                elif parsed[0] == "net":
                    networks.add(parsed[1])
                else:
                    domains.add(parsed[1])
        finally:
            if stream is not sys.stdin:
                stream.close()

    out_domains = compact_domains(domains)
    out_networks = compact_networks(networks)

    lines = []
    if args.format == "clash":
        lines += [f"DOMAIN-SUFFIX,{d}" for d in out_domains]
        lines += [
            f"{'IP-CIDR' if n.version == 4 else 'IP-CIDR6'},{n},no-resolve"
            for n in out_networks
        ]
    else:
        lines += out_domains
        lines += [str(n) for n in out_networks]

    text = "\n".join(lines) + ("\n" if lines else "")
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)

    if args.stats:
        print(
            json.dumps(
                {
                    "input_rules": seen,
                    "skipped_unparsed": skipped,
                    "domains_in": len(domains),
                    "domains_out": len(out_domains),
                    "networks_in": len(networks),
                    "networks_out": len(out_networks),
                    "rules_out": len(lines),
                },
                indent=2,
            ),
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
