# Güvenlik Politikası (Security Policy)

Bu proje, açık veri entegrasyonlarının güvenliğini ve veri bütünlüğünü ciddiye alır.

## Desteklenen Sürümler

Aşağıdaki tabloda güvenlik güncellemelerini aktif olarak alan sürümler belirtilmiştir:

| Sürüm | Destek Durumu |
| --- | --- |
| `0.4.x` | Destekleniyor |
| `< 0.4.0` | Desteklenmiyor |

## Yerleşik Güvenlik Korumaları

- **SSRF ve Ana Bilgisayar İzin Listesi:** `get_csv()` ve `stream_csv_rows()` varsayılan olarak yalnızca resmi belediye alan adlarına (`openapi.izmir.bel.tr`, `acikveri.bizizmir.com`, `openfiles.izmir.bel.tr`, `www.eshot.gov.tr`) izin verir; özel yansılar için `allowed_csv_hosts` parametresi kullanılabilir. Özel, loopback, link-local ve gizlenmiş IP adresleri her durumda engellenir.
- **DNS Rebinding, Proxy ve Yerel Ağ Koruması:** Bağlantı katmanı DNS çözümlemesini doğrulayarak doğrudan doğrulanmış IP'ye bağlanır ve uyumsuz `httpx`/`httpcore` iç yapısında fail-closed (`RuntimeError`) davranır; HTTP yönlendirmeleri her adımda yeniden doğrulanır. `IzmirClient` üzerinde `trust_env=False` ayarlıdır: `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY` ve `~/.netrc` yok sayılır (böylece proxy veya `.netrc` üzerinden IP sabitleme aşılamaz ve kimlik bilgisi sızmaz); özel CA sertifikaları için `SSL_CERT_FILE`/`SSL_CERT_DIR` desteklenmeye devam eder. Üretim varsayılanlarını zayıflatmadan çevrimdışı test yazmak için yerel HTTP sunucusu yerine `MockIzmirClient` veya `respx` kullanın.
- **Köken Bazlı Yetkilendirme:** `api_key` ile gönderilen `Authorization: Bearer` başlığı yalnızca `base_url` kökenine eklenir ve farklı kökene yönlendirmede temizlenir.
- **Yol ve CSV Formül Koruması:** Çift kodlanmış veya ters eğik çizgili path traversal girişimleri, geçersiz CKAN aksiyonları ve uç nokta segment enjeksiyonları engellenir; CLI CSV çıktısında formül enjeksiyonu (`=`, `+`, `-`, `@`) etkisizleştirilir.

Bu mekanizmaların teknik ayrıntıları, tasarım gerekçeleri ve bilinen sınırları için [Network Security & SSRF](docs/concepts/02-network-security-and-ssrf.md) ve [Input & Output Safety](docs/concepts/03-input-and-output-safety.md) belgelerine bakın.

## Güvenlik Açığı Bildirimi

Bir güvenlik açığı tespit ettiyseniz lütfen bunu herkese açık GitHub Issue olarak bildirmeyin.

1. **İletişim Kanalı:** Bildiriminizi doğrudan `atacanymc@gmail.com` adresine e-posta ile gönderin.
2. **Bildirim Detayları:**
   - Açığın türü ve etkisi (SSRF, Path Traversal, DoS vb.)
   - Yeniden üretim adımları veya kavram kanıtlama (PoC) kodu
   - Etkilenen kütüphane bileşenleri veya fonksiyonlar
3. **Yanıt Süresi:** Bildirimlere en geç 48 saat içinde ilk yanıt verilir.
4. **Düzeltme ve Yayınlama:** Güvenlik açığı doğrulandıktan sonra bir yama hazırlanır, sürüm yayınlanır ve katkı veren araştırmacıya teşekkür edilir.
