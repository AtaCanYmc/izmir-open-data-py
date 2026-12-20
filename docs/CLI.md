# İzmir Open Data Terminal CLI Dokümantasyonu

`izmir-data`, İzmir Büyükşehir Belediyesi Açık Veri Portalı ve REST servislerini terminal üzerinden doğrudan sorgulamak için geliştirilmiş bir komut satırı aracıdır.

## Kurulum ve Çalıştırma

Projeyi yerel olarak kurduğunuzda `izmir-data` komutu terminalinizde kullanılabilir hale gelir:

```bash
uv pip install -e .
```

Komut çalıştırıldığında yardım ve seçenekler:

```bash
izmir-data --help
```

Tüm veri sorgulama komutları ortak çıktı seçeneklerini destekler:
- `-f, --format`: Çıktı biçimi (`table`, `json`, `csv`, `ndjson`; varsayılan: `table`)
- `--compact`: JSON çıktısını tek satır sıkıştırılmış biçimde yazdırır
- `--timeout`: İstek zaman aşımı süresi (saniye)

---

## Komutlar

### 1. `izmir-data get <dataset_id>`

Belirli bir belediye CBS veya REST veri setini çeker ve terminalde tablo, JSON, CSV veya NDJSON olarak görüntüler.

```bash
izmir-data get cbs/afetaciltoplanmaalani
izmir-data get cbs/plajlar --format json --compact
izmir-data get cbs/hastaneler --format csv
```

*Not: Tablo modunda terminal okunabilirliğini korumak için ilk 6 sütun gösterilir. Ek sütunlar tablo altında listelenir.*

---

### 2. `izmir-data search <query>`

`acikveri.bizizmir.com` portalındaki 260'tan fazla veri setinde başlık, etiket, kurum ve açıklama araması yapar.

```bash
izmir-data search <query> [--limit <sayi>] [--offset <sayi>] [--fq <ifade>] [--organization <slug>] [--tag <etiket>] [--sort <ifade>] [--format table|json|csv|ndjson]
```

**Örnekler:**
```bash
izmir-data search tuvalet --limit 5
izmir-data search otopark --organization ulasim --sort "metadata_modified desc" --format json
izmir-data search eshot --tag ulasim --format csv
```

---

### 3. `izmir-data inspect <dataset>`

Bir CKAN veri setinin üst verilerini, kaynaklarını ve sorgulanabilir Datastore alan şemasını inceler.

```bash
izmir-data inspect akilli-tuvaletler
izmir-data inspect akilli-tuvaletler --format json
```

---

### 4. `izmir-data datastore <resource_id>`

Belirli bir CKAN Datastore kaynağının (resource UUID) kayıtlarını filtreler, sıralar ve seçilen biçimde listeler.

```bash
izmir-data datastore <resource_id> [--limit <sayi>] [--offset <sayi>] [--query <metin>] [--filter alan=deger] [--fields a,b] [--sort "alan asc"] [--format table|json|csv|ndjson]
```

**Örnekler:**
```bash
izmir-data datastore d87de3c1-9bc0-4a8c-842a-90cd2a30d03a --limit 5
izmir-data datastore d87de3c1-9bc0-4a8c-842a-90cd2a30d03a --filter ILCE=KONAK --fields ILCE,ADI --format ndjson
```

---

### 5. `izmir-data stats <resource_id>`

Bir CKAN Datastore kaynağının toplam kayıt sayısını, alan listesini ve isteğe bağlı olarak `--by` alanına göre değer dağılımını özetler.

```bash
izmir-data stats d87de3c1-9bc0-4a8c-842a-90cd2a30d03a --by ILCE --limit 1000
izmir-data stats d87de3c1-9bc0-4a8c-842a-90cd2a30d03a --by ILCE --format json
```

---

### 6. `izmir-data health`

Belediye OpenAPI ve CKAN uç noktalarının erişilebilirliğini, yanıt gecikmesini ve şema kaymasını kontrol eder. Genel durum `unhealthy` olduğunda `1` çıkış kodu döner.

```bash
izmir-data health
izmir-data health --format json --timeout 10
```

---

### 7. `izmir-data completion <shell>`

`bash`, `zsh` veya `fish` için kabuk otomatik tamamlama betiği üretir.

```bash
izmir-data completion zsh
izmir-data completion bash
izmir-data completion fish
```
