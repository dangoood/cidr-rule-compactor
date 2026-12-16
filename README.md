# cidr-rule-compactor

Zero-dependency Python CLI that shrinks proxy routing rule lists
(Clash / Mihomo / sing-box style) without changing what they match.

Rule lists copied from several sources tend to accumulate duplicates,
CIDRs already covered by a wider range, adjacent CIDRs that could be
one entry, and domain suffixes made redundant by a parent suffix.
This tool removes all of that in one pass.

## Usage

```bash
# from a file, plain output
python3 cidr_rule_compactor.py rules.txt > compact.txt

# from stdin, with statistics on stderr
cat rules.txt | python3 cidr_rule_compactor.py --stats

# Clash classical format
python3 cidr_rule_compactor.py --format clash rules.txt -o clash-rules.txt

# merge several lists at once
python3 cidr_rule_compactor.py a.txt b.txt c.txt -o merged.txt
```

## Input formats (mixed freely, one rule per line)

| Form | Example |
| --- | --- |
| CIDR | `10.0.0.0/8`, `2001:db8::/32` |
| Bare IP | `192.0.2.1` (treated as `/32`) |
| Domain suffix | `example.com`, `+.example.com` |
| Clash classical | `DOMAIN-SUFFIX,example.com`, `IP-CIDR,10.0.0.0/8,no-resolve` |
| Comments | lines starting with `#` or `;`, plus inline ` # ...` |

## What gets removed

- Exact duplicates
- CIDRs fully covered by a wider CIDR (`10.1.0.0/16` next to `10.0.0.0/8`)
- Adjacent CIDRs that collapse (`192.0.2.0/25` + `192.0.2.128/25` → `192.0.2.0/24`)
- Domain suffixes covered by a parent (`sub.example.com` next to `example.com`)

Unparseable lines are skipped and counted in `--stats` output
(`skipped_unparsed`), never silently turned into rules.

## Example

Input:

```text
example.com
sub.example.com
10.0.0.0/8
10.1.0.0/16
192.0.2.0/25
192.0.2.128/25
```

Output:

```text
example.com
10.0.0.0/8
192.0.2.0/24
```

## Requirements

Python 3.9+, standard library only.
