"""API client for Neve Assari (Keycloak OAuth + internal JSON API)."""
from __future__ import annotations

from datetime import date
import logging
from typing import Any

import aiohttp
from bs4 import BeautifulSoup

from .const import API_REFERER, BASE_URL, CONSUMER_URL, USAGE_HOUR_URL, USER_DETAILS_URL

_LOGGER = logging.getLogger(__name__)


class CannotConnect(Exception):
    """Error to indicate we cannot connect."""


class InvalidAuth(Exception):
    """Error to indicate there is invalid auth."""


def parse_metering_points(data: Any) -> dict[str, str]:
    """Map GSRN to a street address for each active electricity consumption contract."""
    points: dict[str, str] = {}
    for customership in data.get("customerships") or []:
        for contract in customership.get("contracts") or []:
            mp = contract.get("mp") or {}
            gsrn = mp.get("gsrn")
            if (
                not gsrn
                or contract.get("utility") != "electricity"
                or contract.get("subType") != "consumption"
                or contract.get("endDate")
            ):
                continue
            address = mp.get("address") or {}
            city = " ".join(
                part for part in (address.get("zip"), address.get("city")) if part
            )
            label = ", ".join(
                part for part in (address.get("street"), city) if part
            )
            points[gsrn] = label or contract.get("name") or gsrn
    return points


class NeveAssariApiClient:
    """Client to interact with Neve Assari."""

    def __init__(
        self,
        username: str,
        password: str,
        metering_point: str | None = None,
    ) -> None:
        self._username = username
        self._password = password
        self._metering_point = metering_point
        self._session: aiohttp.ClientSession | None = None

    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Create a dedicated cookie-jar session."""
        if self._session is None or self._session.closed:
            jar = aiohttp.CookieJar(unsafe=True)
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64; rv:132.0) "
                    "Gecko/20100101 Firefox/132.0"
                ),
                "Accept": "application/json, text/html, */*",
            }
            self._session = aiohttp.ClientSession(cookie_jar=jar, headers=headers)
        return self._session

    async def close(self) -> None:
        """Close the aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def async_login(self) -> None:
        """Perform Keycloak OAuth2 login flow directly via OIDC auth endpoint."""
        session = await self._ensure_session()
        session.cookie_jar.clear()

        try:
            # 1. Start the site's own OAuth flow (/oauth/authorize sets the state cookies
            #    that /oauth/callback checks), which redirects to the Keycloak login page
            async with session.get(CONSUMER_URL, allow_redirects=True) as resp:
                html = await resp.text()
                final_url = str(resp.url)
                if resp.status >= 400:
                    raise CannotConnect(
                        f"Keycloak auth endpoint returned HTTP {resp.status}"
                    )

            # 2. Parse Keycloak login form action URL
            soup = BeautifulSoup(html, "html.parser")
            form = soup.find("form", {"id": "kc-form-login"}) or soup.find("form")

            if not form or not form.get("action"):
                _LOGGER.debug("Login page HTML (truncated): %s", html[:1000])
                raise CannotConnect(
                    f"Could not find Keycloak login form on {final_url}"
                )

            action_url = form["action"]
            if action_url.startswith("/"):
                action_url = f"{BASE_URL}{action_url}"

            payload = {
                "username": self._username,
                "password": self._password,
                "credentialId": "",
            }

            # 3. Submit credentials; aiohttp follows the redirect to /oauth/callback,
            #    which sets the site's login cookies. The final page's status doesn't matter.
            async with session.post(
                action_url, data=payload, allow_redirects=True
            ) as login_resp:
                if "/login-actions/authenticate" in str(login_resp.url):
                    raise InvalidAuth("Invalid email or password")

            # 4. The site's backend sets its HttpOnly assari.sid cookie on API calls like this one;
            #    usage requests are rejected without it.
            async with session.get(USER_DETAILS_URL, allow_redirects=False) as details_resp:
                if details_resp.status != 200:
                    raise CannotConnect(
                        f"Session check failed with HTTP {details_resp.status}"
                    )

        except (aiohttp.ClientError, TimeoutError) as err:
            raise CannotConnect(f"Connection error during login: {err}") from err

    async def _request_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        """Make an authenticated GET request and re-login once if session expired."""
        session = await self._ensure_session()

        for attempt in range(2):
            try:
                async with session.get(
                    url,
                    params=params,
                    headers={"Referer": API_REFERER},
                    allow_redirects=False,
                ) as resp:
                    if resp.status in (401, 403, 302, 303, 307):
                        if attempt == 0:
                            _LOGGER.debug(
                                "Session expired or unauthenticated, logging in..."
                            )
                            await self.async_login()
                            continue
                        raise InvalidAuth("Authentication failed after retry")

                    resp.raise_for_status()
                    return await resp.json()

            except aiohttp.ClientResponseError as err:
                if err.status in (401, 403) and attempt == 0:
                    await self.async_login()
                    continue
                raise CannotConnect(f"API error: {err}") from err
            except (aiohttp.ClientError, TimeoutError) as err:
                raise CannotConnect(f"Connection error: {err}") from err

        raise CannotConnect("Failed to fetch data after retry")

    async def async_get_metering_points(self) -> dict[str, str]:
        """Return the active electricity consumption metering points, GSRN -> address."""
        data = await self._request_json(USER_DETAILS_URL)
        return parse_metering_points(data)

    async def async_get_hourly(
        self, start: date, end: date
    ) -> list[dict[str, Any]] | None:
        """Fetch hourly consumption between two dates (inclusive), at most one year.

        Returns None when the API answers 500, which it does for periods before the
        metering point has any data.
        """
        if not self._metering_point:
            raise CannotConnect("No metering point selected")
        mp = self._metering_point
        try:
            return await self._request_json(
                USAGE_HOUR_URL,
                params={"start": start.isoformat(), "end": end.isoformat(), "mp": mp},
            )
        except CannotConnect as err:
            if "API error: 500" in str(err):
                return None
            raise