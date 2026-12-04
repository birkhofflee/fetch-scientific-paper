"""Single-hop HTTP transport: HTTPX handles redirects and reapplies the PAC per hop."""
import asyncio
import io
import os
import threading
import time

import httpx
import pycurl
from pypac.parser import PACFile

PAC_URL = "http://wpad.polimi.it/wpad.dat"
PROXY = "proxy.polimi.it:8080"
_local = threading.local()


def _route(url):
    if time.monotonic() >= getattr(_local, "expires", 0):
        response = httpx.get(PAC_URL, trust_env=False, timeout=15)
        response.raise_for_status()
        _local.pac = PACFile(response.text)
        _local.expires = time.monotonic() + 3600
    decision = _local.pac.find_proxy_for_url(str(url), url.host)
    route = (decision or "").strip().rstrip(";").strip()
    if route not in ("DIRECT", f"PROXY {PROXY}"):
        raise ValueError("Unexpected route in Polimi PAC")
    return route


class PolimiTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request):
        return await asyncio.to_thread(self._get, request)

    @staticmethod
    def _get(request):
        if request.method != "GET" or request.url.scheme not in ("http", "https"):
            raise ValueError("Polimi transport supports HTTP(S) GET only")
        route = _route(request.url)
        body = io.BytesIO()
        headers = []

        def header(line):
            if line.startswith(b"HTTP/"):
                headers.clear()  # Ignore CONNECT and intermediate Digest challenges.
                body.seek(0)
                body.truncate()
            elif b":" in line:
                key, value = line.split(b":", 1)
                headers.append((key, value.strip()))

        curl = pycurl.Curl()
        try:
            curl.setopt(pycurl.URL, str(request.url))
            curl.setopt(pycurl.TIMEOUT, 30)
            curl.setopt(pycurl.HTTPHEADER, [
                f"{k}: {v}" for k, v in request.headers.items()
                if k not in ("host", "proxy-authorization")
            ])
            curl.setopt(pycurl.PROXY, "" if route == "DIRECT" else PROXY)
            if route != "DIRECT":
                username = os.environ.get("POLIMI_PROXY_USER")
                password = os.environ.get("POLIMI_PROXY_PASSWORD")
                if not username or not password:
                    raise ValueError("Set POLIMI_PROXY_USER and POLIMI_PROXY_PASSWORD for proxy access")
                curl.setopt(pycurl.NOPROXY, "")
                curl.setopt(pycurl.PROXYAUTH, pycurl.HTTPAUTH_DIGEST)
                curl.setopt(pycurl.PROXYUSERNAME, username)
                curl.setopt(pycurl.PROXYPASSWORD, password)
            curl.setopt(pycurl.WRITEFUNCTION, body.write)
            curl.setopt(pycurl.HEADERFUNCTION, header)
            curl.perform()
            return httpx.Response(curl.getinfo(pycurl.RESPONSE_CODE), headers=headers,
                                  stream=httpx.ByteStream(body.getvalue()))
        finally:
            curl.close()
