import whois
from datetime import datetime
from ..utils import log_info, log_error, log_warning, BOLD, RESET, CYAN, GREEN


def _fmt_date(value):
    """Return a readable string for date values that may be a list or a datetime."""
    if isinstance(value, list):
        value = value[0]
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S UTC")
    return str(value) if value else "N/A"


def _fmt_list(value):
    """Return a readable string for values that may be a list or scalar."""
    if not value:
        return "N/A"
    if isinstance(value, list):
        return ", ".join(str(v) for v in value if v)
    return str(value)


def lookup_domain(domain):
    """Performs a WHOIS lookup and prints registration details."""
    log_info(f"Running WHOIS lookup for: {domain}")

    try:
        w = whois.whois(domain)
    except whois.WhoisError as e:
        log_error(f"WHOIS query failed: {e}")
        return
    except Exception as e:
        log_error(f"Unexpected error: {e}")
        return

    if not w or not w.domain_name:
        log_warning("No WHOIS data found. The domain may be unregistered or the registry may restrict WHOIS.")
        return

    print(f"\n{BOLD}WHOIS Results:{RESET}")
    print(f"  {CYAN}Domain:{RESET}       {_fmt_list(w.domain_name).upper()}")
    print(f"  {CYAN}Registrar:{RESET}    {_fmt_list(w.registrar)}")
    print(f"  {CYAN}Created:{RESET}      {_fmt_date(w.creation_date)}")
    print(f"  {CYAN}Expires:{RESET}      {_fmt_date(w.expiration_date)}")
    print(f"  {CYAN}Updated:{RESET}      {_fmt_date(w.updated_date)}")
    print(f"  {CYAN}Status:{RESET}       {_fmt_list(w.status)}")
    print(f"  {CYAN}Name Servers:{RESET} {_fmt_list(w.name_servers)}")

    # Registrant contact (often redacted for privacy)
    print(f"\n  {BOLD}Registrant:{RESET}")
    print(f"    Name:    {_fmt_list(w.name)}")
    print(f"    Org:     {_fmt_list(w.org)}")
    print(f"    Email:   {_fmt_list(w.emails)}")
    print(f"    Country: {_fmt_list(w.country)}")
    print(f"    DNSSEC:  {_fmt_list(w.dnssec)}")
