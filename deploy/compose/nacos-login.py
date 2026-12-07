"""First boot on a dedicated Nacos volume; verify credentials on subsequent starts."""
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

def post(path, fields):
    req = "http://nacos:8848/nacos/v3/auth/user/" + path
    with urlopen(req, data=urlencode(fields).encode(), timeout=3) as response:
        return json.load(response)

password = os.environ["RW_NACOS_PASSWORD"]
fields = {"username": "nacos", "password": password}
for attempt in range(60):
    try:
        try:
            token = post("login", fields)
        except HTTPError as error:
            if error.code not in (401, 403):
                raise
            post("admin", {"password":password})
            token = post("login", fields)
        if not token.get("accessToken"):
            raise SystemExit("Nacos login did not return an access token; inspect the isolated volume.")
        print("Nacos authentication ready.")
        break
    except HTTPError as error:
        if error.code not in (404, 502, 503, 500):
            raise SystemExit(f"Nacos admin setup rejected (HTTP {error.code}); existing credentials not changed.") from None
    except (URLError, TimeoutError, ConnectionError):
        pass
    time.sleep(2)
else:
    raise SystemExit("Nacos API not ready; check nacos container logs.")
