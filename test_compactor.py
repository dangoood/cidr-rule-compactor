"""Smoke tests: python3 test_compactor.py"""

from cidr_rule_compactor import compact_domains, compact_networks, parse_line
import ipaddress


def test_parse():
    assert parse_line("# comment") is None
    assert parse_line("+.Example.COM.") == ("domain", "example.com")
    assert parse_line("DOMAIN-SUFFIX,example.org") == ("domain", "example.org")
    kind, net = parse_line("IP-CIDR,10.0.0.0/8,no-resolve")
    assert kind == "net" and str(net) == "10.0.0.0/8"
    kind, net = parse_line("192.0.2.1")
    assert kind == "net" and str(net) == "192.0.2.1/32"
    assert parse_line("not a rule!!") is None


def test_domains():
    assert compact_domains({"example.com", "sub.example.com", "other.net"}) == [
        "example.com",
        "other.net",
    ]


def test_networks():
    nets = {
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("10.1.0.0/16"),
        ipaddress.ip_network("192.0.2.0/25"),
        ipaddress.ip_network("192.0.2.128/25"),
    }
    assert [str(n) for n in compact_networks(nets)] == ["10.0.0.0/8", "192.0.2.0/24"]


if __name__ == "__main__":
    test_parse()
    test_domains()
    test_networks()
    print("all tests passed")
