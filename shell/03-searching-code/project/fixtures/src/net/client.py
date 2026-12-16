import json
from urllib.request import urlopen


def fetch_url(url, timeout=5):
    # TODO: add retries
    with urlopen(url, timeout=timeout) as response:
        return response.read()


def fetch_json(url):
    return json.loads(fetch_url(url))
