#!/usr/bin/env python3
"""Draw site/assets/izmir-map.svg from live ESHOT, Metro and İZBAN data.

Needs network access, so it is run by hand when the stop network changes:

    uv run python scripts/build_map.py
"""

from __future__ import annotations

import asyncio
import math
from collections.abc import Iterable
from pathlib import Path

from izmir_open_data import IzmirClient

OUTPUT = Path(__file__).resolve().parent.parent / "site" / "assets" / "izmir-map.svg"

WIDTH, HEIGHT = 1600, 800
WEST, EAST, SOUTH = 26.55, 27.35, 38.275
SCALE = WIDTH / (EAST - WEST)
LAT_SCALE = SCALE / math.cos(math.radians(38.42))


def project(lon: float, lat: float) -> tuple[int, int]:
    return round((lon - WEST) * SCALE), round(HEIGHT - (lat - SOUTH) * LAT_SCALE)


def dots(points: Iterable[tuple[float, float]]) -> str:
    """Encode points as zero-length path segments; round caps render them as dots."""
    visible = {
        (x, y)
        for x, y in (project(*p) for p in points)
        if 0 <= x <= WIDTH and 0 <= y <= HEIGHT
    }
    return "".join(f"M{x} {y}h0" for x, y in sorted(visible))


def line(points: Iterable[tuple[float, float]]) -> str:
    return "M" + "L".join(f"{x} {y}" for x, y in (project(*p) for p in points))


async def main() -> None:
    async with IzmirClient(retry=True) as client:
        stops, metro, izban = await asyncio.gather(
            client.eshot.get_duraklar(),
            client.metro.get_istasyon_list(),
            client.izban.get_istasyon_list(),
        )

    stop_points = [
        (s["BOYLAM"], s["ENLEM"])
        for s in stops
        if isinstance(s.get("BOYLAM"), float) and isinstance(s.get("ENLEM"), float)
    ]
    metro_points = [
        (float(s.Boylam), float(s.Enlem)) for s in sorted(metro, key=lambda s: s.Sira)
    ]
    izban_points = [
        (float(s["Boylam"]), float(s["Enlem"]))
        for s in sorted(izban, key=lambda s: s["IstasyonSirasi"])
    ]

    OUTPUT.write_text(
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" fill="none" stroke-linecap="round" stroke-linejoin="round">
<path stroke="#7fdbe2" stroke-width="3" stroke-opacity=".85" d="{dots(stop_points)}"/>
<path stroke="#ff8a5c" stroke-width="2" stroke-opacity=".55" d="{line(izban_points)}"/>
<path stroke="#ff8a5c" stroke-width="7" d="{dots(izban_points)}"/>
<path stroke="#fff" stroke-width="2" stroke-opacity=".6" d="{line(metro_points)}"/>
<path stroke="#fff" stroke-width="7" d="{dots(metro_points)}"/>
</svg>
""",
        encoding="utf-8",
    )
    print(f"{len(stops)} ESHOT, {len(metro)} Metro, {len(izban)} İZBAN -> {OUTPUT}")


if __name__ == "__main__":
    asyncio.run(main())
