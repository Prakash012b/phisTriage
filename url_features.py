
from urllib.parse import urlsplit
import ipaddress


def extract_url_features(raw_url):
    
    # Extract numerical and boolean features from a URL.
    #This function analyses the URL text locally.
    #It does not visit or send requests to the URL.
    

    if not isinstance(raw_url, str):
        raise ValueError("URL must be text.")

    raw_url = raw_url.strip()

    if not raw_url:
        raise ValueError("Please enter a URL.")

    if len(raw_url) > 2048:
        raise ValueError("URL is too long.")

    # Add a default scheme if the user leaves it out.
    if "://" not in raw_url:
        raw_url = "https://" + raw_url

    try:
        parsed_url = urlsplit(raw_url)
        hostname = parsed_url.hostname
    except ValueError:
        raise ValueError("Invalid URL format.")

    # Only allow HTTP and HTTPS URLs.
    if parsed_url.scheme.lower() not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    if not hostname:
        raise ValueError("The URL must contain a hostname.")

    hostname = hostname.lower().rstrip(".")

    if not hostname:
        raise ValueError("The URL must contain a valid hostname.")

    # Check whether the hostname is an IP address.
    try:
        ipaddress.ip_address(hostname)
        has_ip_address = 1
    except ValueError:
        has_ip_address = 0

    # Split the hostname into individual sections.
    hostname_parts = hostname.split(".")

    # Extract URL characteristics.
    features = {
        "url_length": len(raw_url),
        "hostname_length": len(hostname),
        "path_length": len(parsed_url.path),
        "query_length": len(parsed_url.query),

        "dot_count": hostname.count("."),
        "hyphen_count": hostname.count("-"),
        "digit_count": sum(char.isdigit() for char in hostname),

        "has_ip_address": has_ip_address,
        "uses_https": int(parsed_url.scheme.lower() == "https"),
        "has_at_symbol": int("@" in parsed_url.netloc),

        "subdomain_count": max(0, len(hostname_parts) - 2),

        "has_punycode": int(
            any(part.startswith("xn--") for part in hostname_parts)
        ),
    }

    return features
