"""Downloads JSON and keeps a local copy, so repeat runs are quick and polite."""

import json
import os
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import httpx2

from mockingbull.data import DataError


class Fetcher:
    def __init__(
        self, client: httpx2.Client, cache: Path, clock: Callable[[], float] = time.time
    ) -> None:
        self._client = client
        self._cache = cache
        self._clock = clock

    def get(
        self, source: str, url: str, headers: Mapping[str, str], cache_as: str, max_age_hours: float
    ) -> Any | None:
        """Return parsed JSON, or None if the source has nothing at this address."""
        path = self._cache / cache_as
        if path.exists() and self._clock() - path.stat().st_mtime < max_age_hours * 3600:
            return _parse(source, path.read_text(encoding="utf-8"))

        try:
            response = self._client.get(url, headers=headers)
        except httpx2.HTTPError as error:
            raise DataError(f"could not reach {source}") from error
        if response.status_code == 404:
            return None
        if response.status_code in (401, 403):
            raise DataError(f"{source} refused the request; check its setting in .env")
        if response.status_code == 429:
            raise DataError(f"{source} says there were too many requests; try again later")
        if response.status_code != 200:
            raise DataError(f"{source} returned status {response.status_code}")

        parsed = _parse(source, response.text)  # before saving, so a bad reply is never kept
        self._cache.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".partial")
        partial.write_text(response.text, encoding="utf-8")
        os.replace(partial, path)
        return parsed


def _parse(source: str, text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError as error:
        raise DataError(f"{source} sent something that isn't JSON") from error
