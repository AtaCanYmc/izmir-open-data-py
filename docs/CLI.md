# Terminal aracı: izmir-data

`izmir-data`, belediyenin REST servislerini ve `acikveri.bizizmir.com` kataloğunu terminalden sorgular. Çıktıyı tablo, JSON, CSV veya NDJSON olarak verir.

## Kurulum

```bash
# macOS / Linux
brew install AtaCanYmc/tap/izmir-data

# Kurmadan çalıştırma
uvx --from izmir-open-data-py izmir-data get nobetcieczaneler

# Python ortamına kurma
pip install izmir-open-data-py
```

Tüm komutları görmek için `izmir-data --help`, tek bir komutun seçenekleri için `izmir-data search --help` yazın.

## Ortak seçenekler

Veri döndüren bütün komutlar bu seçenekleri kabul eder:

| Seçenek | Açıklama | Varsayılan |
| --- | --- | --- |
| `--format`, `-f` | `table`, `json`, `csv` veya `ndjson` | `table` |
| `--compact` | JSON çıktısını tek satıra indirir | kapalı |
| `--timeout` | İstek zaman aşımı (saniye) | `30`, `health` için `10` |

Veri çekilemediğinde komutlar sıfırdan farklı bir çıkış koduyla biter; betiklerde doğrudan kontrol edebilirsiniz.

## get

`openapi.izmir.bel.tr/api/ibb/` altındaki bir veri setini çeker. Argüman, bu adresten sonraki yoldur.

```bash
izmir-data get nobetcieczaneler
izmir-data get cbs/afetaciltoplanmaalani
izmir-data get cbs/hastaneler --format csv > hastaneler.csv
```

Tablo görünümü ilk 6 sütunu gösterir, kalanların adlarını tablonun altında listeler. Bütün alanlar için `json`, `csv` veya `ndjson` kullanın.

`ibb/` dışındaki servislere (İZSU, İZBAN, Metro, BİSİM) CLI ile değil, [Python istemcisiyle](CLIENT.md) erişilir. CBS katmanlarının yolları [CBS şartnamesinde](specs/CBS.md) listelenir.

## search

Katalogdaki veri setlerinde başlık, etiket ve açıklama araması yapar.

```bash
izmir-data search otopark --limit 5
izmir-data search otobüs --organization eshot --sort "metadata_modified desc"
izmir-data search hat --tag otobüs --format csv
```

| Seçenek | Açıklama |
| --- | --- |
| `--limit`, `-l` | Gösterilecek sonuç sayısı (varsayılan `10`) |
| `--offset` | Başlangıç sırası |
| `--organization` | Yayıncı kurumun slug değeri, örneğin `eshot`, `izsu`, `izelman-a-s` |
| `--tag` | Etiket; Türkçe karakterleriyle birebir yazılır |
| `--fq` | Ham CKAN filtre ifadesi; birden çok kez verilebilir |
| `--sort` | CKAN sıralama ifadesi |

Kurum slug değerlerini `client.ckan.list_organizations()` döndürür.

## inspect

Bir veri setinin kaynaklarını ve sorgulanabilir alanlarını gösterir. `datastore` ve `stats` için gereken kaynak kimliğini buradan alırsınız.

```bash
izmir-data inspect akilli-tuvaletler
```

## datastore

Bir CKAN Datastore kaynağının kayıtlarını filtreler, sıralar ve listeler.

```bash
izmir-data datastore d87de3c1-9bc0-4a8c-842a-90cd2a30d03a \
  --filter ILCE=KONAK \
  --fields TESIS_ADI,ILCE,MAHALLE \
  --sort "MAHALLE asc"
```

```text
Toplam kayıt: 3 (Gösterilen: 3)

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━━━┓
┃ TESIS_ADI                          ┃ ILCE  ┃ MAHALLE   ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━━━┩
│ AKILLI WC-HAVA KOMUTANLIĞI KARŞISI │ KONAK │ GÖZTEPE   │
├────────────────────────────────────┼───────┼───────────┤
│ AKILLI WC-ALSANCAK LİMAN YANI      │ KONAK │ UMURBEY   │
├────────────────────────────────────┼───────┼───────────┤
│ AKILLI WC-KONAK VİYADÜK            │ KONAK │ YEŞİLTEPE │
└────────────────────────────────────┴───────┴───────────┘
```

| Seçenek | Açıklama |
| --- | --- |
| `--limit`, `-l` | Kayıt sayısı (varsayılan `10`) |
| `--offset` | Başlangıç sırası |
| `--query`, `-q` | Tam metin araması |
| `--filter` | `ALAN=DEĞER`; birden çok kez verilebilir |
| `--fields` | Virgülle ayrılmış alan adları |
| `--sort` | Sıralama ifadesi, örneğin `"ILCE asc"` |

Kaynakta bulunmayan bir alan adı verirseniz portal `409` döndürür. Alan adlarını önce `inspect --format json` ile kontrol edin.

## stats

Kaynağın toplam kayıt sayısını ve alanlarını özetler. `--by` verilirse o alandaki değer dağılımını da sayar.

```bash
izmir-data stats d87de3c1-9bc0-4a8c-842a-90cd2a30d03a --by ILCE
```

Dağılım, `--limit` kadar kayıtlık örneklemden hesaplanır; örneklem büyüklüğü çıktıda yazar.

## health

Belediye servislerinin erişilebilirliğini, gecikmesini ve beklenen alanların hâlâ dönüp dönmediğini denetler. Genel durum `unhealthy` olduğunda çıkış kodu `1` olur.

```bash
izmir-data health
izmir-data health --format json --timeout 10
```

## completion

`bash`, `zsh` veya `fish` için otomatik tamamlama betiği üretir.

```bash
izmir-data completion zsh > ~/.zfunc/_izmir-data
```

## Boru hatlarında kullanım

`csv`, `json` ve `ndjson` çıktıları başlık paneli içermez, doğrudan başka bir araca aktarılabilir:

```bash
# Karşıyaka'daki nöbetçi eczaneler ("KARŞIYAKA 1", "KARŞIYAKA 2" gibi bölgeler)
izmir-data get nobetcieczaneler --format ndjson | jq -r 'select(.Bolge | startswith("KARŞIYAKA")) | .Adi'

# İlçelere göre plaj sayısı
izmir-data get cbs/plajlar --format ndjson | jq -r .ILCE | sort | uniq -c | sort -rn
```
