# İzmir Open Data MCP Sunucusu Dokümantasyonu

Proje, yapay zeka asistanlarının (Claude Desktop, Cursor, VS Code vb.) İzmir Büyükşehir Belediyesi Açık Veri Portalı ile doğrudan etkileşim kurabilmesi için **Model Context Protocol (MCP)** standartlarını destekler.

`izmir-open-data-py`, `FastMCP` altyapısı üzerine inşa edilmiş entegre bir stdio sunucusu sunar. Tüm üst düzey araçlar argüman sınır doğrulaması ve `64 KB` yanıt boyutu koruması uygular.

## Nasıl Başlatılır?

```bash
# Geliştirici / Debug modunda başlatmak için:
izmir-mcp dev

# Standart MCP I/O aktarımı ile başlatmak için:
izmir-mcp run
```

## Claude Desktop ile Kurulum

`claude_desktop_config.json` dosyanıza şu tanımlamayı ekleyebilirsiniz:

```json
{
  "mcpServers": {
    "izmir-open-data": {
      "command": "izmir-mcp",
      "args": ["run"]
    }
  }
}
```

*Not: Paket bir sanal ortam (`.venv`) içindeyse `command` alanına sanal ortamdaki mutlak `izmir-mcp` yolunu yazın.*

## Sağlanan Araçlar (Tools)

### Üst Düzey Katalog ve Sorgu Araçları

1. **`search_datasets(query, limit=10, offset=0, fq=None, sort=None)`**
   CKAN veri seti kataloğunda arama yapar ve kısa veri seti özetleri döndürür.
2. **`inspect_dataset(dataset, resource_limit=20)`**
   Bir CKAN veri setini, kaynaklarını ve sorgulanabilir Datastore kaynaklarının alan şemasını döndürür.
3. **`query_datastore(resource_id, query=None, filters=None, fields=None, sort=None, limit=20, offset=0)`**
   CKAN Datastore kaynağını filtre, alan seçimi, tam metin araması, sıralama ve sayfalama ile sorgular.
4. **`find_nearby_stops(latitude, longitude, limit=10)`**
   Verilen WGS84 enlem ve boylama en yakın ESHOT otobüs duraklarını mesafeye göre sıralı döndürür.
5. **`summarize_datastore(resource_id, group_by=None, sample_limit=500, top_n=20)`**
   Datastore kaynağının toplam kayıt sayısını, alan şemasını ve isteğe bağlı `group_by` alan dağılımını özetler.

### Genel Servis Araçları

6. **`list_endpoints()`**
   `IzmirClient` içindeki tüm ad alanlarını ve çağrılabilir servis metotlarını listeler.
7. **`call_endpoint(namespace, endpoint_name, kwargs_dict=None, args=None)`**
   Belirli bir servis ad alanındaki metodu pozisyonel veya anahtar kelime argümanlarıyla çağırır.
8. **`get_dataset(dataset_id)`**
   *(Geriye dönük uyumluluk için korunur.)* `ibb/{dataset_id}` yoluna ham HTTP GET isteği atar.
