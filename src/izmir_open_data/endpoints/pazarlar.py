import re
from datetime import date, datetime

from pydantic import BaseModel

from izmir_open_data.core.dates import normalize_date
from izmir_open_data.core.types import DefaultOnemliYer, OnemliYerWrapper
from izmir_open_data.endpoints.base import BaseEndpoint

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
_TR_DATE_RE = re.compile(r"^\d{1,2}[./]\d{1,2}[./]\d{4}\Z")


def _format_endpoint_date(tarih: date | datetime | str) -> str:
    if isinstance(tarih, bool) or not isinstance(tarih, (date, datetime, str)):
        raise ValueError(f"Geçersiz tarih değeri: {tarih!r}")
    if isinstance(tarih, (date, datetime)):
        return tarih.strftime("%Y-%m-%d")
    trimmed = tarih.strip()
    if not trimmed or any(ord(c) < 32 or ord(c) == 127 for c in trimmed):
        raise ValueError(f"Geçersiz tarih değeri: {tarih!r}")
    if _ISO_DATE_RE.fullmatch(trimmed) or _TR_DATE_RE.fullmatch(trimmed):
        normalized = normalize_date(trimmed)
        if normalized:
            return normalized
        raise ValueError(f"Geçersiz tarih değeri: {tarih!r}")
    try:
        parsed_dt = datetime.fromisoformat(trimmed.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Geçersiz tarih değeri: {tarih!r}") from exc
    return parsed_dt.strftime("%Y-%m-%d")


class PazarYerleri(DefaultOnemliYer):
    pass


class HalFiyat(BaseModel):
    OrtalamaUcret: float
    MalAdi: str
    Birim: str
    AsgariUcret: float
    AzamiUcret: float
    MalId: int
    tarih: str | None
    HalTuru: int
    MalTipId: int
    MalTipAdi: str
    Gorsel: str


class HalFiyatResponse(BaseModel):
    BultenTarihi: str
    HalFiyatListesi: list[HalFiyat]


class PazarlarEndpoint(BaseEndpoint):
    async def get_list(self) -> OnemliYerWrapper[PazarYerleri]:
        """
        Semt pazar yerlerinin listesi, günleri ve konum bilgileri içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/semt-pazar-yerleri
        """
        return await self._client.get(
            "ibb/cbs/pazaryerleri", response_model=OnemliYerWrapper[PazarYerleri]
        )

    async def get_balik_hal_fiyatlari(
        self, tarih: date | datetime | str
    ) -> HalFiyatResponse:
        """
        Balık hal fiyatlarını içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/balik-hal-fiyatlari
        """
        formatted_date = _format_endpoint_date(tarih)
        return await self._client.get(
            f"ibb/halfiyatlari/balik/{formatted_date}",
            response_model=HalFiyatResponse,
        )

    async def get_sebze_meyve_hal_fiyatlari(
        self, tarih: date | datetime | str
    ) -> HalFiyatResponse:
        """
        Sebze ve meyve hal fiyatlarını içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/sebze-ve-meyve-hal-fiyatlari
        """
        formatted_date = _format_endpoint_date(tarih)
        return await self._client.get(
            f"ibb/halfiyatlari/sebzemeyve/{formatted_date}",
            response_model=HalFiyatResponse,
        )
