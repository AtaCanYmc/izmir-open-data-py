# MCP sunucusu: izmir-mcp

`izmir-mcp`, Claude Desktop ve Cursor gibi yapay zeka araçlarının İzmir açık verisini sorgulamasını sağlayan bir [Model Context Protocol](https://modelcontextprotocol.io/) sunucusudur. FastMCP üzerine kuruludur ve `stdio` üzerinden haberleşir.

## Kurulum

En az kurulum isteyen yol `uvx` kullanmaktır; paketi izole bir ortamda kendisi indirir. [uv](https://docs.astral.sh/uv/) kurulu olmalıdır.

### Claude Desktop

`claude_desktop_config.json` dosyasına ekleyin. Dosya macOS'ta `~/Library/Application Support/Claude/`, Windows'ta `%APPDATA%\Claude\` altındadır.

```json
{
  "mcpServers": {
    "izmir-open-data": {
      "command": "uvx",
      "args": ["--from", "izmir-open-data-py", "izmir-mcp"]
    }
  }
}
```

### Claude Code

```bash
claude mcp add izmir-open-data -- uvx --from izmir-open-data-py izmir-mcp
```

### Cursor

Claude Desktop ile aynı JSON tanımını projenizdeki `.cursor/mcp.json` dosyasına yazın.

### Kurulu komutla

Paketi Homebrew veya `pip` ile kurduysanız `uvx` gerekmez; `command` değerini `izmir-mcp` yapın ve `args` satırını kaldırın. Paket bir sanal ortamdaysa komutun mutlak yolunu yazın.

## Ne sorabilirsiniz?

- "Konak'ta bu gece hangi eczaneler nöbetçi?"
- "38.4192, 27.1287 konumuna en yakın beş otobüs durağı hangisi?"
- "Açık veri portalında otoparkla ilgili hangi veri setleri var?"
- "Akıllı tuvaletler ilçelere göre nasıl dağılıyor?"

## Araçlar

| Araç | Ne yapar? |
| --- | --- |
| `search_datasets` | Katalogda arama yapar, kısa veri seti özetleri döndürür |
| `inspect_dataset` | Bir veri setinin kaynaklarını ve alan şemasını döndürür |
| `query_datastore` | Datastore kaynağını filtre, alan seçimi, arama ve sıralamayla sorgular |
| `summarize_datastore` | Kayıt sayısını, alanları ve bir alanın değer dağılımını özetler |
| `find_nearby_stops` | Verilen koordinata en yakın ESHOT duraklarını mesafeye göre sıralar |
| `list_endpoints` | İstemcideki bütün servis metotlarını listeler |
| `call_endpoint` | Listelenen bir metodu argümanlarıyla çağırır |
| `get_dataset` | `ibb/{dataset_id}` yolundaki ham veriyi getirir (geriye dönük uyumluluk) |

### Parametreler

```python
search_datasets(query, limit=10, offset=0, fq=None, sort=None)
inspect_dataset(dataset, resource_limit=20)
query_datastore(
    resource_id,
    query=None,
    filters=None,
    fields=None,
    sort=None,
    limit=20,
    offset=0,
)
summarize_datastore(resource_id, group_by=None, sample_limit=500, top_n=20)
find_nearby_stops(latitude, longitude, limit=10)
list_endpoints(namespace=None)
call_endpoint(namespace, endpoint_name, kwargs_dict=None, args=None)
get_dataset(dataset_id)
```

## Sınırlar

Bütün MCP araçları (`call_endpoint` ve `get_dataset` dahil) argümanları doğrular ve yanıtı 64 KB ile sınırlar. Sınır aşıldığında araç hata döndürür; `limit` değerini düşürmek veya `fields` ile daha az alan seçmek gerekir. `search_datasets` ve `query_datastore` yanıtları sayfalama için `has_more` ve `next_offset` alanlarını içerir. Mimari ayrıntılar, `stdio` akış hijyeni ve serileştirme sınırları için bkz. [MCP architecture](concepts/07-mcp-architecture.md).

| Parametre | Üst sınır |
| --- | --- |
| `search_datasets.limit` | 50 |
| `query_datastore.limit` | 100 |
| `summarize_datastore.sample_limit` | 1000 |
| `find_nearby_stops.limit` | 50 |

## Kendi aracınızı ekleme

Sunucu nesnesi dışa açıktır; kendi araçlarınızı aynı sunucuya kaydedebilirsiniz. Çalışan örnek: [`examples/mcp_example.py`](../examples/mcp_example.py).

Sunucuyu elle denemek için MCP Inspector'ı kullanın:

```bash
npx @modelcontextprotocol/inspector uvx --from izmir-open-data-py izmir-mcp
```
