import dns.resolver
import dns.zone
import dns.query
import dns.exception
from ..utils import log_info, log_error, log_warning, BOLD, RESET, CYAN, GREEN, YELLOW


# Record types to enumerate
RECORD_TYPES = ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA"]


def _resolve(domain, rtype, resolver):
    """Resolve a single record type; returns list of strings or empty list."""
    try:
        answers = resolver.resolve(domain, rtype, lifetime=5)
        return [str(r) for r in answers]
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
        return []
    except dns.exception.Timeout:
        return ["(timeout)"]
    except Exception as e:
        return [f"(error: {e})"]


def _try_zone_transfer(domain, nameservers):
    """Attempt an AXFR zone transfer against each nameserver."""
    results = []
    for ns in nameservers:
        ns = ns.rstrip(".")
        try:
            z = dns.zone.from_xfr(dns.query.xfr(ns, domain, timeout=5))
            names = sorted(z.nodes.keys())
            results.append((ns, [str(n) + "." + domain for n in names if str(n) != "@"]))
            return results  # one success is enough
        except Exception:
            pass
    return results


def enumerate_dns(domain):
    """Enumerates DNS records for a domain and attempts zone transfer."""
    log_info(f"Running DNS recon on: {domain}")

    resolver = dns.resolver.Resolver()
    resolver.timeout = 5
    resolver.lifetime = 10

    found_any = False

    print(f"\n{BOLD}DNS Records for {domain}:{RESET}")

    nameservers = []
    for rtype in RECORD_TYPES:
        records = _resolve(domain, rtype, resolver)
        if records and records != ["(timeout)"]:
            found_any = True
            print(f"\n  {CYAN}{rtype} Records:{RESET}")
            for r in records:
                print(f"    {r}")
            if rtype == "NS":
                nameservers = [r.rstrip(".") for r in records]
        elif records == ["(timeout)"]:
            log_warning(f"{rtype} lookup timed out.")

    if not found_any:
        log_warning("No DNS records found. The domain may not exist or DNS may be unreachable.")
        return

    # Attempt zone transfer (almost always fails on properly configured servers,
    # but a success reveals the full zone — a significant misconfiguration)
    print(f"\n  {CYAN}Zone Transfer (AXFR) Attempt:{RESET}")
    if not nameservers:
        print(f"    {YELLOW}No nameservers found, skipping.{RESET}")
        return

    transfers = _try_zone_transfer(domain, nameservers)
    if transfers:
        for ns, hosts in transfers:
            print(f"    {GREEN}Success via {ns} — zone transfer allowed (misconfiguration!){RESET}")
            for host in hosts[:20]:
                print(f"      {host}")
            if len(hosts) > 20:
                print(f"      ... and {len(hosts) - 20} more")
    else:
        print(f"    Zone transfer refused by all nameservers (expected).")
