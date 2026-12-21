import json
import logging
import math
import re
import urllib.parse
from datetime import date
from typing import Any, Literal

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel

from izmir_open_data.core.csv_utils import parse_csv_records
from izmir_open_data.core.dates import normalize_date
from izmir_open_data.core.exceptions import APIError, ParsingError
from izmir_open_data.core.retry import execute_with_retry, parse_retry_after
from izmir_open_data.core.security import create_safe_transport, validate_eshot_hat_no
from izmir_open_data.core.types import DefaultOnemliYer, OnemliYerWrapper
from izmir_open_data.endpoints.base import BaseEndpoint

logger = logging.getLogger(__name__)


class EshotDurak(DefaultOnemliYer):
    pass


class EshotHat(BaseModel):
    HAT_NO: int
    HAT_ADI: str
    GUZERGAH_ACIKLAMA: str
    ACIKLAMA: str
    HAT_BASLANGIC: str
    HAT_BITIS: str


class EshotHareketSaati(BaseModel):
    HAT_NO: int
    TARIFE_ID: int
    GIDIS_SAATI: str
    DONUS_SAATI: str
    SIRA: int
    GIDIS_ENGELLI_DESTEGI: str
    DONUS_ENGELLI_DESTEGI: str
    BISIKLETLI_GIDIS: str
    BISIKLETLI_DONUS: str
    GIDIS_ELEKTRIKLI_OTOBUS: str
    DONUS_ELEKTRIKLI_OTOBUS: str


class EshotHatHareketSaati(BaseModel):
    Tarih: str
    HatNo: str
    SaatNo: float
    Saat: str
    Tarife: str | None = None
    Engelli: str
    Cift_Engelli: str
    Elektrikli: str
    Bisikletli: str
    Yon: str
    AracTipiKodu: float
    AracTipiAdi: str
    ServisSuresi: int
    IsyeriId: float
    IsyeriAdi: str
    Sezon: int
    SezonAdi: str
    Program: int
    ProgramAdi: str


class EshotHatHareketSaatleriResponse(BaseModel):
    Kod: int
    DataId: int | str | None = None
    Mesaj: str | None = None
    Data: list[EshotHatHareketSaati] | None
    DataKayitSayisi: int


class EshotDurakCSV(BaseModel):
    DURAK_ID: int
    DURAK_ADI: str
    ENLEM: float
    BOYLAM: float
    DURAKTAN_GECEN_HATLAR: str


class EshotHatGuzergah(BaseModel):
    HAT_NO: int
    YON: int
    BOYLAM: float
    ENLEM: float


class EshotBaglantiTipi(BaseModel):
    BAGLANTI_TIP_ID: int
    BAGLANTI_TIPI: str


class EshotBaglantiHat(BaseModel):
    BAGLANTI_TIP_ID: int
    HAT_NO: int
    HAT_ADI: str
    GUZERGAH_ACIKLAMA: str
    ACIKLAMA: str
    HAT_BASLANGIC: str
    HAT_BITIS: str
    GIDIS_CALISMA_SAATI: str
    DONUS_CALISMA_SAATI: str


class YaklasanOtobus(BaseModel):
    KalanDurakSayisi: int
    HattinYonu: int
    KoorY: float
    BisikletAparatliMi: bool
    KoorX: float
    EngelliMi: bool
    HatNumarasi: int
    HatAdi: str
    OtobusId: int


class EshotSiraliDurak(BaseModel):
    hatNo: str
    yon: int
    durakAdi: str
    durakId: str
    sira: int


class HatOtobusKonumlariResponse(BaseModel):
    HataMesaj: str
    HatOtobusKonumlari: list[YaklasanOtobus]


class EshotEndpoint(BaseEndpoint):
    async def get_hat_hareket_saatleri(
        self,
        hat_no: int,
        yon: Literal[1, 2],
        tarih: date | str | None = None,
    ) -> EshotHatHareketSaatleriResponse:
        """Get departures for a single route and direction on a given date.

        When tarih is omitted, ESHOT uses the current date in Türkiye.
        """
        if type(hat_no) is not int or hat_no <= 0:
            raise ValueError("hat_no must be a positive integer.")
        if type(yon) is not int or yon not in (1, 2):
            raise ValueError("yon must be 1 (outbound) or 2 (return).")
        normalized_date = None
        if tarih is not None:
            if not isinstance(tarih, (date, str)):
                raise ValueError("tarih must be a valid date.")
            normalized_date = normalize_date(tarih)
            if normalized_date is None:
                raise ValueError("tarih must be a valid date.")
        return await self._client.get_open_data(
            "AcikVeriEshot/Seferler/HareketSaatleriniGetir",
            response_model=EshotHatHareketSaatleriResponse,
            params={
                "hatNo": hat_no,
                "yon": yon,
                "tarih": date.fromisoformat(normalized_date).strftime("%d.%m.%Y")
                if normalized_date is not None
                else None,
            },
        )

    async def get_hatlar(self) -> list[EshotHat]:
        """
        ESHOT hatlarının listesini içeren web servisi (CSV).
        Tüm hat verilerini tek seferde döndürür (~441 hat).

        Kaynak: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hatlari.csv
        """
        return await self._client.get_csv(
            "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hatlari.csv"
        )

    async def get_hareket_saatleri(self) -> list[EshotHareketSaati]:
        """
        ESHOT otobüs hareket saatlerini içeren web servisi (CSV).
        Tüm hareket saati verilerini tek seferde döndürür (~101,000+ kayıt).

        Kaynak: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hareketsaatleri.csv
        """
        return await self._client.get_csv(
            "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hareketsaatleri.csv"
        )

    async def get_duraklar(self) -> list[EshotDurakCSV]:
        """
        ESHOT otobüs duraklarının listesini içeren web servisi (CSV).
        Tüm durak verilerini tek seferde döndürür (~11,770 durak).

        Kaynak: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-duraklari.csv
        """
        return await self._client.get_csv(
            "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-duraklari.csv",
            delimiter=";",
            string_columns=["DURAKTAN_GECEN_HATLAR"],
        )

    async def get_hat_guzergahlari(self) -> list[EshotHatGuzergah]:
        """
        ESHOT hat güzergahlarını içeren web servisi (CSV).
        Her hat için gidiş (YON=1) ve dönüş (YON=2) koordinat noktalarını içerir.
        Tüm güzergah verilerini tek seferde döndürür (~560,000+ nokta).

        Kaynak: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hat-guzergahlari.csv
        """
        return await self._client.get_csv(
            "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-hat-guzergahlari.csv"
        )

    async def get_baglanti_tipleri(self) -> list[Any]:
        """
        Otobüs hatlarının diğer ulaşım araçları ile bağlantı tiplerini içeren web servisi (CSV/JSON).
        Metro, İzban, Vapur, Havaalanı, Otogar gibi bağlantı tiplerini listeler.

        Kaynak: https://acikveri.bizizmir.com/dataset/otobus-hatlarinin-diger-ulasim-araclari-ile-baglanti-tipleri
        """
        url = "https://acikveri.bizizmir.com/dataset/f0964595-53e0-4b94-bf11-9423f8bb595e/resource/c228da75-adfd-422a-a480-2a4c7ffa7586/download/eshot-otobus-baglanti-tipleri.csv"
        cache_key = f"ESHOT_BAGLANTI:{url}"

        if self._client.cache is not None:
            cached = await self._client.cache.get(cache_key)
            if cached is not None:
                return cached

        async def _fetch() -> list[Any]:
            response = await self._client.fetch_raw(url)
            if not response.is_success:
                raise APIError(
                    f"API response error: {response.status_code}",
                    response.status_code,
                    retry_after_ms=parse_retry_after(
                        response.headers.get("Retry-After")
                    ),
                    url=url,
                )
            text = response.text
            trimmed = text.lstrip("\ufeff").strip()
            if trimmed.startswith("{"):
                try:
                    parsed = json.loads(trimmed)
                except json.JSONDecodeError as exc:
                    raise ParsingError(f"Geçersiz JSON yanıtı: {exc}", url=url) from exc
                data_items = parsed.get("Data") if isinstance(parsed, dict) else None
                if isinstance(data_items, list):
                    try:
                        parsed_items = []
                        for item in data_items:
                            if not isinstance(item, dict):
                                raise TypeError("Beklenen kayıt tipi dict değil")
                            parsed_items.append(
                                {
                                    "BAGLANTI_TIP_ID": int(item["Id"]),
                                    "BAGLANTI_TIPI": str(item["Adi"]),
                                }
                            )
                        return parsed_items
                    except (TypeError, KeyError, ValueError) as exc:
                        raise ParsingError(
                            f"Geçersiz JSON veri yapısı: {exc}", url=url
                        ) from exc
            return parse_csv_records(text, delimiter=";")

        result = (
            await execute_with_retry(_fetch, self._client.retry_config)
            if self._client.retry_config
            else await _fetch()
        )

        if self._client.cache is not None and result is not None:
            await self._client.cache.set(cache_key, result)

        return result

    async def get_baglanti_hatlari(self) -> list[EshotBaglantiHat]:
        """
        Diğer ulaşım araçları ile bağlantılı otobüs hatlarının listesini içeren web servisi (CSV).
        Her hattın hangi ulaşım aracına bağlantılı olduğunu ve çalışma saatlerini gösterir (~583 kayıt).

        Kaynak: https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-baglantili-hatlar.csv
        """
        return await self._client.get_csv(
            "https://openfiles.izmir.bel.tr/211488/docs/eshot-otobus-baglantili-hatlar.csv"
        )

    async def get_yakin_durak_list(
        self, enlem: float, boylam: float
    ) -> list[Any] | OnemliYerWrapper[EshotDurak]:
        """
        Koordinat (enlem, boylam) değerlerine göre en yakın ESHOT otobüs duraklarını listeler.
        Kaynak: https://openapi.izmir.bel.tr/api/ibb/cbs/noktayayakinduraklar
        """
        if (
            isinstance(enlem, bool)
            or isinstance(boylam, bool)
            or not isinstance(enlem, (int, float))
            or not isinstance(boylam, (int, float))
            or not math.isfinite(enlem)
            or not math.isfinite(boylam)
            or not (-90.0 <= enlem <= 90.0)
            or not (-180.0 <= boylam <= 180.0)
        ):
            raise ValueError(
                f"Geçersiz koordinat değerleri: enlem={enlem}, boylam={boylam}"
            )
        qs = urllib.parse.urlencode(
            {
                "x": boylam,
                "y": enlem,
                "inCoordSys": "EPSG:4326",
                "outCoordSys": "EPSG:4326",
            }
        )
        return await self._client.get(f"ibb/cbs/noktayayakinduraklar?{qs}")

    async def get_duraga_yaklasan_otobus_list(
        self, durak_id: int
    ) -> list[YaklasanOtobus]:
        """
        Bir durağa yaklaşan otobüslerin listesi, konumu ve diğer bilgilerini içeren web servisi.

        Kaynak: https://openapi.izmir.bel.tr/api/iztek/duragayaklasanotobusler/{durakId}
        :param durak_id: Durak numarası (ESHOT durak listesinden alınabilir)
        """
        if isinstance(durak_id, bool) or not isinstance(durak_id, int):
            raise ValueError(f"Geçersiz durak_id değeri: {durak_id}")
        return await self._client.get(f"iztek/duragayaklasanotobusler/{durak_id}")

    async def get_hattin_yaklasan_otobusleri(
        self, hat_id: int, durak_id: int
    ) -> list[YaklasanOtobus]:
        """
        Bir hattın belirli bir durağa yaklaşan otobüslerinin konum ve diğer bilgilerini içeren web servisi.

        Kaynak: https://openapi.izmir.bel.tr/api/iztek/hattinyaklasanotobusleri/{hatId}/{durakId}
        :param hat_id: Hat numarası
        :param durak_id: Durak numarası
        """
        if isinstance(hat_id, bool) or not isinstance(hat_id, int):
            raise ValueError(f"Geçersiz hat_id değeri: {hat_id}")
        if isinstance(durak_id, bool) or not isinstance(durak_id, int):
            raise ValueError(f"Geçersiz durak_id değeri: {durak_id}")
        return await self._client.get(
            f"iztek/hattinyaklasanotobusleri/{hat_id}/{durak_id}"
        )

    async def get_hat_otobus_konumlari(self, hat_id: int) -> HatOtobusKonumlariResponse:
        """
        Numarası girilen hatta ait otobüslerin anlık konum bilgilerini içeren web servisi.

        Kaynak: https://openapi.izmir.bel.tr/api/iztek/hatotobuskonumlari/{hatId}
        :param hat_id: Hat numarası
        """
        if isinstance(hat_id, bool) or not isinstance(hat_id, int):
            raise ValueError(f"Geçersiz hat_id değeri: {hat_id}")
        return await self._client.get(f"iztek/hatotobuskonumlari/{hat_id}")

    async def scrap_eshot_sirali_durak_listesi(
        self,
        hat_no: str,
        yon: Literal[0, 1],
        *,
        throw_on_error: bool = False,
    ) -> list[EshotSiraliDurak]:
        """
        ESHOT duraklarının sıralı listesini çeken web servisi.

        Belirli bir hat numarası ve yön için durak listesini sıralı olarak döndürür.
        Gidiş için 0, dönüş için 1 değeri kullanılmalıdır.

        Kaynak: https://www.eshot.gov.tr/tr/UlasimSaatleri/{hatNo}/288
        :param hat_no: Hat numarası (ör: '390')
        :param yon: 0: Gidiş, 1: Dönüş
        :param throw_on_error: True ise hata durumunda boş liste yerine istisna fırlatır
        :returns: Sıralı durak listesi
        """
        safe_hat_no = validate_eshot_hat_no(hat_no)
        if isinstance(yon, bool) or yon not in (0, 1):
            raise ValueError(f"Geçersiz yon değeri (0 veya 1 olmalıdır): {yon}")
        url = f"https://www.eshot.gov.tr/tr/UlasimSaatleri/{safe_hat_no}/288"
        try:
            async with httpx.AsyncClient(
                timeout=self._client.default_timeout,
                transport=create_safe_transport(),
                follow_redirects=False,
                trust_env=False,
            ) as client:
                response = await client.post(
                    url,
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    },
                    data={"hatYon": str(yon)},
                )
                response.raise_for_status()
                html = response.text

                soup = BeautifulSoup(html, "html.parser")
                stops = []
                for block in soup.select(".block-transfer"):
                    ul = block.select_one("ul.transfer")
                    if ul:
                        stops = [li.text.strip() for li in ul.select("li.ring")]
                        if stops:
                            break

                result = []
                for idx, durak in enumerate(stops):
                    sep_idx = durak.rfind(" - ")
                    raw_name = durak if sep_idx == -1 else durak[:sep_idx]
                    durak_adi = re.sub(r"^\d+\.\s*", "", raw_name).strip() or "-"
                    durak_id = (
                        "-" if sep_idx == -1 else (durak[sep_idx + 3 :].strip() or "-")
                    )
                    result.append(
                        EshotSiraliDurak(
                            hatNo=hat_no,
                            yon=yon,
                            durakAdi=durak_adi,
                            durakId=durak_id,
                            sira=idx + 1,
                        )
                    )
                return result
        except Exception as e:
            if throw_on_error:
                raise
            logger.warning("ESHOT durakları çekilirken hata oluştu: %s", e)
            return []
