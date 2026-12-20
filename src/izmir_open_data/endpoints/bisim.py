from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from izmir_open_data.endpoints.base import BaseEndpoint


class BisimIstasyon(BaseModel):
    """BİSİM istasyon kaydı (`izulas/bisim/istasyonlar`)."""

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    IstasyonId: int
    IstasyonAdi: str
    Kapasite: int | None = None
    BisikletSayisi: int | None = None
    Koordinat: str | None = None
    Durumu: int | str | None = None

    @field_validator("Kapasite", "BisikletSayisi", mode="before")
    @classmethod
    def _empty_str_to_none(cls, v: Any) -> Any:
        if isinstance(v, str) and not v.strip():
            return None
        return v


class BisimIstasyonResponse(BaseModel):
    """BİSİM istasyon listesi yanıt sarmalayıcısı (`{"istasyonlar": [...]}`)."""

    model_config = ConfigDict(populate_by_name=True, extra="allow")

    istasyonlar: list[BisimIstasyon] = Field(default_factory=list)

    @field_validator("istasyonlar", mode="before")
    @classmethod
    def _set_empty_list_if_none(cls, v: Any) -> Any:
        return [] if v is None else v


class BisimEndpoint(BaseEndpoint):
    async def get_istasyon_list(self) -> dict[str, Any]:
        """
        İstasyonların konum, kapasite ve bisiklet sayılarını içeren web servisi.

        Geriye dönük uyumluluk için ham JSON (`dict`) döndürür. Tipli doğrulama için
        `client.get("izulas/bisim/istasyonlar", response_model=BisimIstasyonResponse)`
        kullanılabilir.

        Kaynak: https://acikveri.bizizmir.com/dataset/bisim-istasyonlari
        """
        return await self._client.get("izulas/bisim/istasyonlar")
