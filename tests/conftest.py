"""Shared pytest fixtures for osint-simple tests."""
import pytest
import sys
import os

# Ensure the project root is on the path so `osint_simple` is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ---------------------------------------------------------------------------
# Sample HTML fixtures reused by multiple tests
# ---------------------------------------------------------------------------

# NOTE: Onion v3 addresses use base32 encoding — only [a-z] and digits [2-7] are valid.
# Using invalid chars (0, 1, 8, 9) causes the source regex to silently skip results.

AHMIA_RESULT_HTML = """
<html><body>
<li class="result">
  <h4><a href="http://examplexyz234567abcdefgh.onion/page">Hidden Service Alpha</a></h4>
  <p>Some description about alpha.</p>
  <span class="last_seen">2 days ago</span>
</li>
<li class="result">
  <h4><a href="http://anotheraddr234567abcdefg.onion/">Beta Service</a></h4>
  <p>Beta description.</p>
  <span class="last_seen">1 week ago</span>
</li>
</body></html>
"""

AHMIA_RESULT_OLD_HTML = """
<html><body>
<li class="result">
  <h4><a href="http://oldserviceaddr234567abcd.onion/">Old Hidden Service</a></h4>
  <p>Old description.</p>
  <span class="last_seen">2 years ago</span>
</li>
</body></html>
"""

AHMIA_EMPTY_HTML = """
<html><body><p>No results found.</p></body></html>
"""

UNSTRUCTURED_HTML = """
<html><body>
<p>Check out http://unstructuredaddr234567ab.onion/path for more info.</p>
<p>Also see unstructuredaddr234567abc.onion here.</p>
<p>Ignore this: http://juhanurmihxlp77nkq76byazcldy2hlmovfu2epvl5ankdibsot4csyd.onion/</p>
</body></html>
"""

WAYBACK_CDX_RESPONSE = [
    ["timestamp", "original", "statuscode"],
    ["20200101120000", "http://example.com/", "200"],
    ["20210615083000", "http://example.com/page", "301"],
]

WAYBACK_CDX_EMPTY = [["timestamp", "original", "statuscode"]]

IP_API_SUCCESS = {
    "status": "success",
    "query": "8.8.8.8",
    "country": "United States",
    "countryCode": "US",
    "regionName": "California",
    "region": "CA",
    "city": "Mountain View",
    "isp": "Google LLC",
    "org": "Google Public DNS",
    "lat": 37.386,
    "lon": -122.0838,
}

IP_API_FAIL = {
    "status": "fail",
    "message": "private range",
    "query": "192.168.1.1",
}
