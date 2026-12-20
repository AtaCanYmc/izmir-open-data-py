from typing import Any, Generic, TypeVar

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

T = TypeVar("T")


class DefaultOnemliYer(BaseModel):
    """CBS önemli yer kaydı. Canlı servisin büyük harfli anahtarlarını da (`ADI`, `ILCE`) kabul eder."""

    model_config = ConfigDict(populate_by_name=True)

    id: int | None = Field(None, alias="Id", validation_alias=AliasChoices("Id", "ID"))
    adi: str | None = Field(
        None, alias="Adi", validation_alias=AliasChoices("Adi", "ADI")
    )
    aciklama: str | None = Field(
        None, alias="Aciklama", validation_alias=AliasChoices("Aciklama", "ACIKLAMA")
    )
    boylam: float | None = Field(
        None, alias="Boylam", validation_alias=AliasChoices("Boylam", "BOYLAM")
    )
    enlem: float | None = Field(
        None, alias="Enlem", validation_alias=AliasChoices("Enlem", "ENLEM")
    )
    ilce_id: int | None = Field(
        None, alias="IlceId", validation_alias=AliasChoices("IlceId", "ILCEID")
    )
    ilce_adi: str | None = Field(
        None, alias="IlceAdi", validation_alias=AliasChoices("IlceAdi", "ILCE", "Ilce")
    )
    mahalle_id: int | None = Field(
        None, alias="MahalleId", validation_alias=AliasChoices("MahalleId", "MAHALLEID")
    )
    mahalle_adi: str | None = Field(
        None, alias="MahalleAdi", validation_alias=AliasChoices("MahalleAdi", "MAHALLE")
    )
    kapi_no: str | None = Field(
        None, alias="KapiNo", validation_alias=AliasChoices("KapiNo", "KAPINO")
    )
    yol: str | None = Field(
        None, alias="Yol", validation_alias=AliasChoices("Yol", "YOL")
    )
    telefon: str | None = Field(
        None, alias="Telefon", validation_alias=AliasChoices("Telefon", "TELEFON")
    )
    eposta: str | None = Field(
        None, alias="Eposta", validation_alias=AliasChoices("Eposta", "EPOSTA")
    )
    web_adresi: str | None = Field(
        None, alias="WebAdresi", validation_alias=AliasChoices("WebAdresi", "WEBADRESI")
    )
    resim_url: str | None = Field(
        None, alias="ResimUrl", validation_alias=AliasChoices("ResimUrl", "RESIMURL")
    )
    yol_tarifi_kisa: str | None = Field(
        None,
        alias="YolTarifiKisa",
        validation_alias=AliasChoices("YolTarifiKisa", "YOLTARIFIKISA"),
    )

    @field_validator("id", "ilce_id", "mahalle_id", "boylam", "enlem", mode="before")
    @classmethod
    def _empty_str_to_none(cls, v: Any) -> Any:
        if isinstance(v, str) and not v.strip():
            return None
        return v


class OnemliYerWrapper(BaseModel, Generic[T]):
    model_config = ConfigDict(populate_by_name=True)

    kayit_sayisi: int = Field(default=0, alias="kayit_sayisi")
    sayfa_numarasi: int = Field(default=0, alias="sayfa_numarasi")
    sayfa_basina_kayit_sayisi: int = Field(
        default=0,
        validation_alias=AliasChoices(
            "sayfa_basina_kayit_sayisi", "sayfadaki_kayitsayisi"
        ),
    )
    toplam_sayfa_sayisi: int = Field(default=0, alias="toplam_sayfa_sayisi")
    kayitlar: list[T] = Field(
        default_factory=list, validation_alias=AliasChoices("kayitlar", "onemliyer")
    )

    @field_validator("kayitlar", mode="before")
    @classmethod
    def set_empty_list_if_none(cls, v: Any) -> Any:
        return [] if v is None else v
