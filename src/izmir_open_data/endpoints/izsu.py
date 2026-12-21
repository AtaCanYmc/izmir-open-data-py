from datetime import date
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, Field

from izmir_open_data.core.dates import normalize_date
from izmir_open_data.endpoints.base import BaseEndpoint


class SuUretimi(BaseModel):
    uretim_kaynagi: str = Field(alias="UretimKaynagi")
    uretim_miktari: float = Field(alias="UretimMiktari")
    yil: int = Field(alias="Yil")
    ay: int = Field(alias="Ay")


class BarajKuyuUretim(BaseModel):
    tur_adi: str = Field(alias="TurAdi")
    baraj_kuyu_adi: str = Field(alias="BarajKuyuAdi")
    baraj_kuyu_id: int = Field(alias="BarajKuyuId")
    uretim_miktari: float = Field(alias="UretimMiktari")


class GunlukUretimResponse(BaseModel):
    uretim_tarihi: str = Field(alias="UretimTarihi")
    baraj_kuyu_uretimleri: list[BarajKuyuUretim] = Field(alias="BarajKuyuUretimleri")


class SuKaynagi(BaseModel):
    adi: str = Field(alias="Adi")
    enlem: float | None = Field(alias="Enlem", default=None)
    boylam: float | None = Field(alias="Boylam", default=None)
    tur_adi: str = Field(alias="TurAdi")


class BarajSuDurumu(BaseModel):
    su_durumu: float = Field(alias="SuDurumu")
    baraj_kuyu_adi: str = Field(alias="BarajKuyuAdi")
    su_yuksekligi: float = Field(alias="SuYuksekligi")
    kullanilabilir_gol_su_hacmi: float = Field(alias="KullanılabilirGolSuHacmi")
    boylam: float | None = Field(alias="Boylam", default=None)
    tuketilebilir_su_kapasitesi: float = Field(alias="TuketilebilirSuKapasitesi")
    maksimum_su_kapasitesi: float = Field(alias="MaksimumSuKapasitesi")
    baraj_su_durumu_gosterimi: str | None = Field(
        alias="BarajSuDurumuGosterimi", default=None
    )
    minimum_su_yuksekligi: float = Field(alias="MinimumSuYuksekligi")
    doluluk_orani: float = Field(alias="DolulukOrani")
    durum_tarihi: str = Field(alias="DurumTarihi")
    minimum_su_kapasitesi: float = Field(alias="MinimumSuKapasitesi")
    enlem: float | None = Field(alias="Enlem", default=None)
    baraj_kuyu_id: int = Field(alias="BarajKuyuId")
    maksimum_su_yuksekligi: float = Field(alias="MaksimumSuYuksekligi")


class SuAnalizSonucu(BaseModel):
    parametre_kodu: str = Field(alias="ParametreKodu")
    parametre_adi: str = Field(alias="ParametreAdi")
    birim: str = Field(alias="Birim")
    standart: str = Field(alias="Standart")
    parametre_degeri: str = Field(alias="ParametreDegeri")
    sonuc_id: int = Field(alias="SonucId")
    sonuc_tarihi: str = Field(alias="SonucTarihi")
    nokta_kodu: str = Field(alias="NoktaKodu")


class SuAnalizKaydi(BaseModel):
    tarih: str = Field(alias="Tarih")
    nokta_tanimi: str = Field(alias="NoktaTanimi")
    analiz_sonuclari: list[SuAnalizSonucu] = Field(alias="analizSonuclari")


class SuAnalizResponse(BaseModel):
    tum_analizler: list[SuAnalizKaydi] = Field(alias="TumAnalizler")


class BarajKaliteAnalizi(BaseModel):
    parametre_adi: str = Field(alias="ParametreAdi")
    standart: str = Field(alias="Standart")
    birim: str = Field(alias="Birim")
    islenmis_su: str = Field(alias="IslenmisSu")
    islenmemis_su: str = Field(alias="IslenmemisSu")
    regulasyon: str | None = Field(alias="Regulasyon", default=None)


class BarajAnalizGrubu(BaseModel):
    analiz_elemanlari: list[BarajKaliteAnalizi] = Field(alias="AnalizElemanlari")


class BarajAnalizKaydi(BaseModel):
    tarih: str = Field(alias="Tarih")
    analizler: list[BarajAnalizGrubu] = Field(alias="Analizler")


class BarajAnalizResponse(BaseModel):
    baraj_analizleri: list[BarajAnalizKaydi] = Field(alias="BarajAnalizleri")


class KesintiBilgisi(BaseModel):
    kesinti_tarihi: str = Field(alias="KesintiTarihi")
    aciklama: str = Field(alias="Aciklama")
    ilce_adi: str = Field(alias="IlceAdi")
    mahalle_id: list[int] = Field(alias="MahalleID")
    mahalleler: str = Field(alias="Mahalleler")
    tip: str = Field(alias="Tip")
    ariza_giderilme_tarihi: str = Field(alias="ArizaGiderilmeTarihi")
    ilce_id: int = Field(alias="IlceID")
    birim: str = Field(alias="Birim")
    ariza_id: int = Field(alias="ArizaID")
    ariza_durumu: str = Field(alias="ArizaDurumu")
    guncelleme_tarihi: str = Field(alias="GuncellemeTarihi")
    ariza_tip_id: int = Field(alias="ArizaTipID")
    kayit_tarihi: str = Field(alias="KayitTarihi")
    kesinti_suresi: str = Field(alias="KesintiSuresi")
    ongoru: str = Field(alias="Ongoru")


class IzsuSubeBilgisi(BaseModel):
    aktif_mi: bool = Field(alias="AktifMi")
    sube_adresi: str = Field(alias="SubeAdresi")
    enlem: str = Field(alias="ENLEM")
    boylam: str = Field(alias="BOYLAM")
    iletisim_durumu: bool = Field(alias="IletisimDurumu")
    sube_adi: str = Field(alias="SubeAdi")
    sube_telefon: str = Field(alias="SubeTelefon")


class IzsuVezneBilgisi(BaseModel):
    vezne_adi: str = Field(alias="VezneAdi")
    vezne_adresi: str | None = Field(alias="VezneAdresi", default=None)
    enlem: str | None = Field(alias="ENLEM", default=None)
    boylam: str | None = Field(alias="BOYLAM", default=None)
    aktif_mi: bool = Field(alias="AktifMi")
    bolge: str = Field(alias="Bolge")


T = TypeVar("T")


class IzsuApiResponse(BaseModel, Generic[T]):
    """Response envelope used by the new İZSU dam and quality services."""

    data: T | None
    statusCode: int
    ok: bool
    errorMessage: str | None = None


class IzsuTesisReferansi(BaseModel):
    id: UUID
    name: str | None = None


class IzsuTesis(IzsuTesisReferansi):
    entityStatus: int
    lang: int
    index: int
    shortDescription: str | None = None
    longDescription: str | None = None
    damWellFacilityType: int
    maximumWaterCapacity: float
    minimumWaterCapacity: float
    maximumWaterLevel: float
    minimumWaterLevel: float
    usableWaterCapacity: float
    showAnalysisStatus: bool
    showWaterStatus: bool
    showProduction: bool


class IzsuBarajDurumu(BaseModel):
    id: UUID
    date: str | None = None
    waterStatus: float
    usableWaterStatus: float
    occupancyRate: float
    waterLevel: float
    damWellFacility: IzsuTesisReferansi


class IzsuBarajDurumuResponse(IzsuApiResponse[list[IzsuBarajDurumu]]):
    date: str | None = None


class IzsuKaliteOlcumu(BaseModel):
    """Water-quality values retain the provider's decimal and limit notation."""

    rawWater: str | None = None
    treatedWater: str | None = None
    regulasyon: str | None = None
    waterQualityAnalysisParameter: IzsuTesisReferansi | None = None


class IzsuKaliteKaydi(IzsuKaliteOlcumu):
    id: UUID
    analysisDate: str | None = None
    damWellFacility: IzsuTesisReferansi | None = None


class IzsuKaliteParametresi(IzsuKaliteOlcumu):
    unit: str | None = None
    standart: str | None = None


class IzsuKaliteGrubu(BaseModel):
    waterQualityAnalysisType: IzsuTesisReferansi | None = None
    parameters: list[IzsuKaliteParametresi] | None = None


class IzsuGrupluKaliteRaporu(BaseModel):
    analysisDate: str | None = None
    damWellFacility: IzsuTesisReferansi | None = None
    types: list[IzsuKaliteGrubu] | None = None


class IzsuKaliteResponse(IzsuApiResponse[T], Generic[T]):
    analysisDate: str | None = None


class IzsuODataPage(BaseModel, Generic[T]):
    """One page of full records, with the count before applying top and skip."""

    value: list[T]
    total: int | None = Field(default=None, alias="@odata.count")


class IzsuTarife(BaseModel):
    barajMetrekup: str | None = None
    suFiyat: float | None = None
    aboneTipi: str | None = None
    atiksuFiyat: float | None = None
    tur: str | None = None
    gecTarih: str | None = None


class IzsuAboneSayisi(BaseModel):
    yil: int | None = None
    aboneTipiAdi: str | None = None
    ilceAdi: str | None = None
    aboneSayisi: int | None = None


class IzsuSuKayiplari(BaseModel):
    teminServisBaglantisiKayip: float | None = None
    fizikiKayiplar: float | None = None
    izinliTuketim: float | None = None
    faturalanmayanIzinliTuketim: float | None = None
    gelirGetirmeyenSuMiktari: float | None = None
    faturalanOlculmeyenKullanim: float | None = None
    ilce: str | None = None
    faturalanmynOlclmyenKullanim: float | None = None
    sayaclardakiOlcumHatasi: float | None = None
    sistemeGirenSuMiktari: float | None = None
    yil: int | None = None
    faturalanOlculenKullanim: float | None = None
    idariKayiplar: float | None = None
    izinsizTuketim: float | None = None
    faturalanIzinliSuTuketim: float | None = None
    faturalanmayanOlclenKullanim: float | None = None
    gelirGetirenSuMiktari: float | None = None
    depolardaMeydanaGelenKacak: float | None = None
    suKayiplari: float | None = None


class IzsuAskidaFatura(BaseModel):
    faturaAdet: int | None = None
    ilce: str | None = None
    mahalle: str | None = None
    tutar: float | None = None
    kapanmaTarihi: str | None = None


def _odata_params(
    limit: int, offset: int, filter_query: str | None, order_by: str | None
) -> dict[str, str | int | float | bool | None]:
    if type(limit) is not int or not 1 <= limit <= 10_000:
        raise ValueError("limit must be between 1 and 10000.")
    if type(offset) is not int or offset < 0:
        raise ValueError("offset must be a non-negative integer.")
    return {
        "$top": limit,
        "$skip": offset,
        "$count": "true",
        "$filter": filter_query,
        "$orderby": order_by,
    }


def _analysis_params(
    facility_id: UUID | str, analysis_date: date | str | None
) -> dict[str, str | int | float | bool | None]:
    params: dict[str, str | int | float | bool | None] = {
        "damFellFacilityId": str(UUID(str(facility_id)))
    }
    if analysis_date is not None:
        if not isinstance(analysis_date, (date, str)):
            raise ValueError("analysis_date must be a valid date.")
        normalized = normalize_date(analysis_date)
        if normalized is None:
            raise ValueError("analysis_date must be a valid date.")
        params["analysisDate"] = normalized
    return params


class IzsuEndpoint(BaseEndpoint):
    async def get_su_uretimi_dagilimi(self) -> list[SuUretimi]:
        """
        Su üretiminin aylara ve kaynaklara göre dağılımını içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/su-uretiminin-aylara-ve-kaynaklara-gore-dagilimi
        """
        return await self._client.get("izsu/suuretiminindagilimi")

    async def get_gunluk_su_uretimi(self) -> GunlukUretimResponse:
        """
        Günlük su üretimi miktarlarını içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/gunluk-su-uretimi-miktarlari
        """
        return await self._client.get("izsu/gunluksuuretimi")

    async def get_baraj_doluluk_oranlari(self) -> list[BarajSuDurumu]:
        """
        Legacy baraj doluluk servisi. Güncel servis için get_baraj_su_durumu kullanın.

        Kaynak: https://acikveri.bizizmir.com/dataset/barajlarin-doluluk-oranlari
        """
        return await self._client.get("izsu/barajdurum")

    async def get_haftalik_su_analizi(self) -> SuAnalizResponse:
        """
        Legacy haftalık analiz servisi. Güncel servis için get_su_kalite_raporu_gruplu kullanın.

        Kaynak: https://acikveri.bizizmir.com/dataset/haftalik-analiz-sonuclari
        """
        return await self._client.get("izsu/haftaliksuanalizleri")

    async def get_baraj_su_kalite_raporlari(self) -> BarajAnalizResponse:
        """
        Legacy su kalite servisi. Güncel servis için get_su_kalite_raporu kullanın.

        Kaynak: https://acikveri.bizizmir.com/dataset/baraj-su-kalite-raporlari
        """
        return await self._client.get("izsu/barajsukaliteraporlari")

    async def get_ariza_kaynakli_kesinti_list(self) -> list[KesintiBilgisi]:
        """
        Arıza kaynaklı düzensiz su kesintilerinin ilçe, mahalle, kesinti süresi, sebebi ve açıklama verilerini içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/ariza-kaynakli-duzensiz-su-kesintileri
        """
        return await self._client.get("izsu/arizakaynaklisukesintileri")

    async def get_baraj_ve_kuyu_list(self) -> list[SuKaynagi]:
        """
        Legacy baraj ve kuyu servisi. Güncel servis için get_baraj_tesisleri kullanın.

        Kaynak: https://acikveri.bizizmir.com/dataset/baraj-ve-kuyular
        """
        return await self._client.get("izsu/barajvekuyular")

    async def get_izsu_sube_list(self) -> list[IzsuSubeBilgisi]:
        """
        Şube adresleri, telefonları ve konum bilgilerini içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/izsu-sube-ve-vezne-bilgileri
        """
        return await self._client.get("izsu/subeler")

    async def get_izsu_vezne_list(self) -> list[IzsuVezneBilgisi]:
        """
        Vezne adresleri, telefonları ve konum bilgilerini içeren web servisi.

        Kaynak: https://acikveri.bizizmir.com/dataset/izsu-sube-ve-vezne-bilgileri
        """
        return await self._client.get("izsu/vezneler")

    async def get_baraj_tesisleri(self) -> IzsuApiResponse[list[IzsuTesis]]:
        """List current İZSU facilities, including UUIDs used by quality reports."""
        return await self._client.get_open_data(
            "AcikVeriIzsuApi/DamWellFacility",
            response_model=IzsuApiResponse[list[IzsuTesis]],
        )

    async def get_baraj_su_durumu(
        self, *, tarih: date | str | None = None, yil: int | None = None
    ) -> IzsuBarajDurumuResponse:
        """Get dam water levels and occupancy for the latest date, a date, or a year."""
        if tarih is not None and yil is not None:
            raise ValueError("Specify tarih or yil, not both.")
        if yil is not None and (type(yil) is not int or not 1000 <= yil <= 9999):
            raise ValueError("yil must be a four-digit year.")
        normalized_date = None
        if tarih is not None:
            if not isinstance(tarih, (date, str)):
                raise ValueError("tarih must be a valid date.")
            normalized_date = normalize_date(tarih)
            if normalized_date is None:
                raise ValueError("tarih must be a valid date.")
        params = {
            "date": normalized_date,
            "year": yil,
        }
        return await self._client.get_open_data(
            "AcikVeriIzsuApi/DamWaterStatus",
            response_model=IzsuBarajDurumuResponse,
            params=params,
        )

    async def get_su_kalite_raporu(
        self, facility_id: UUID | str, analysis_date: date | str | None = None
    ) -> IzsuKaliteResponse[list[IzsuKaliteKaydi]]:
        """Get measurement results for a facility UUID and optional analysis date."""
        return await self._client.get_open_data(
            "AcikVeriIzsuApi/WaterQualityAnalysisReport",
            response_model=IzsuKaliteResponse[list[IzsuKaliteKaydi]],
            params=_analysis_params(facility_id, analysis_date),
        )

    async def get_su_kalite_raporu_gruplu(
        self, facility_id: UUID | str, analysis_date: date | str | None = None
    ) -> IzsuKaliteResponse[IzsuGrupluKaliteRaporu]:
        """Get the facility's water-quality measurements grouped by analysis type."""
        return await self._client.get_open_data(
            "AcikVeriIzsuApi/WaterQualityAnalysisReport/WithTypeList",
            response_model=IzsuKaliteResponse[IzsuGrupluKaliteRaporu],
            params=_analysis_params(facility_id, analysis_date),
        )

    async def get_tarife_listesi(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        filter_query: str | None = None,
        order_by: str | None = None,
    ) -> IzsuODataPage[IzsuTarife]:
        """Query historical and current water and wastewater tariffs."""
        return await self._client.get_open_data(
            "AcikVeriIzsu/tarife-listesi",
            response_model=IzsuODataPage[IzsuTarife],
            params=_odata_params(limit, offset, filter_query, order_by),
        )

    async def get_abone_sayilari(
        self,
        yil: int,
        ay: int | None = None,
        *,
        limit: int = 100,
        offset: int = 0,
        filter_query: str | None = None,
        order_by: str | None = None,
    ) -> IzsuODataPage[IzsuAboneSayisi]:
        """Query annual or monthly subscriber counts by district and subscriber type."""
        if type(yil) is not int or not 1000 <= yil <= 9999:
            raise ValueError("yil must be a four-digit year.")
        if ay is not None and (type(ay) is not int or not 1 <= ay <= 12):
            raise ValueError("ay must be between 1 and 12.")
        path = f"AcikVeriIzsu/yillik-abone-sayilari/{yil}"
        if ay is not None:
            path += f"/{ay:02d}"
        return await self._client.get_open_data(
            path,
            response_model=IzsuODataPage[IzsuAboneSayisi],
            params=_odata_params(limit, offset, filter_query, order_by),
        )

    async def get_su_kayiplari(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        filter_query: str | None = None,
        order_by: str | None = None,
    ) -> IzsuODataPage[IzsuSuKayiplari]:
        """Query district-level water-loss balances."""
        return await self._client.get_open_data(
            "AcikVeriIzsu/su-kayiplari-listesi",
            response_model=IzsuODataPage[IzsuSuKayiplari],
            params=_odata_params(limit, offset, filter_query, order_by),
        )

    async def get_askida_fatura_listesi(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        filter_query: str | None = None,
        order_by: str | None = None,
    ) -> IzsuODataPage[IzsuAskidaFatura]:
        """Query aggregate suspended and paid water-bill records."""
        return await self._client.get_open_data(
            "AcikVeriIzsu/askida-fatura-listesi",
            response_model=IzsuODataPage[IzsuAskidaFatura],
            params=_odata_params(limit, offset, filter_query, order_by),
        )
