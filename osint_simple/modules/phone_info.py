import phonenumbers
from phonenumbers import geocoder, carrier, timezone as pn_timezone
from phonenumbers import PhoneNumberType, NumberParseException
from ..utils import log_info, log_error, log_warning, BOLD, RESET, CYAN


_TYPE_LABELS = {
    PhoneNumberType.MOBILE: "Mobile",
    PhoneNumberType.FIXED_LINE: "Fixed Line",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed Line or Mobile",
    PhoneNumberType.TOLL_FREE: "Toll-Free",
    PhoneNumberType.PREMIUM_RATE: "Premium Rate",
    PhoneNumberType.SHARED_COST: "Shared Cost",
    PhoneNumberType.VOIP: "VoIP",
    PhoneNumberType.PERSONAL_NUMBER: "Personal Number",
    PhoneNumberType.PAGER: "Pager",
    PhoneNumberType.UAN: "Universal Access Number",
    PhoneNumberType.VOICEMAIL: "Voicemail",
    PhoneNumberType.UNKNOWN: "Unknown",
}


def analyze_phone(phone_number):
    """Analyzes a phone number: country, carrier, line type, timezone."""
    log_info(f"Analyzing phone number: {phone_number}")

    try:
        parsed = phonenumbers.parse(phone_number, None)
    except NumberParseException as e:
        log_error(f"Could not parse phone number: {e}")
        log_warning("Make sure the number is in international format, e.g. +12025550199")
        return

    if not phonenumbers.is_valid_number(parsed):
        log_error("This number is not valid according to the ITU numbering plan.")
        return

    possible = phonenumbers.is_possible_number(parsed)
    number_type = phonenumbers.number_type(parsed)
    region = phonenumbers.region_code_for_number(parsed)
    country = geocoder.description_for_number(parsed, "en")
    carrier_name = carrier.name_for_number(parsed, "en")
    timezones = pn_timezone.time_zones_for_number(parsed)

    # Formatted representations
    e164 = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    intl = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    national = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)

    print(f"\n{BOLD}Phone Number Analysis:{RESET}")
    print(f"  {CYAN}Input:{RESET}        {phone_number}")
    print(f"  {CYAN}E.164:{RESET}        {e164}")
    print(f"  {CYAN}International:{RESET} {intl}")
    print(f"  {CYAN}National:{RESET}     {national}")
    print(f"\n  {CYAN}Country Code:{RESET} +{parsed.country_code}")
    print(f"  {CYAN}Region:{RESET}       {region} — {country}")
    print(f"  {CYAN}Line Type:{RESET}    {_TYPE_LABELS.get(number_type, 'Unknown')}")
    print(f"  {CYAN}Carrier:{RESET}      {carrier_name if carrier_name else 'Unknown (MVNO or prepaid)'}")
    print(f"  {CYAN}Timezones:{RESET}    {', '.join(timezones) if timezones else 'Unknown'}")
    print(f"  {CYAN}Valid:{RESET}        Yes")
    print(f"  {CYAN}Possible:{RESET}     {'Yes' if possible else 'Uncertain'}")
