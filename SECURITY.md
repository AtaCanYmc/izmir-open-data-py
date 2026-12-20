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
- **DNS Rebinding ve Yönlendirme Doğrulaması:** Bağlantı katmanı DNS çözümlemesini doğrulayarak doğrudan doğrulanmış IP'ye bağlanır; HTTP yönlendirmeleri her adımda yeniden doğrulanır.
- **Köken Bazlı Yetkilendirme:** `api_key` ile gönderilen `Authorization: Bearer` başlığı yalnızca `base_url` kökenine eklenir ve farklı kökene yönlendirmede temizlenir.
- **Yol ve CSV Formül Koruması:** Çift kodlanmış veya ters eğik çizgili path traversal girişimleri, geçersiz CKAN aksiyonları ve uç nokta segment enjeksiyonları engellenir; CLI CSV çıktısında formül enjeksiyonu (`=`, `+`, `-`, `@`) etkisizleştirilir.

## Güvenlik Açığı Bildirimi

Bir güvenlik açığı tespit ettiyseniz lütfen bunu herkese açık GitHub Issue olarak bildirmeyin.

1. **İletişim Kanalı:** Bildiriminizi doğrudan `atacanymc@gmail.com` adresine e-posta ile gönderin.
2. **Bildirim Detayları:**
   - Açığın türü ve etkisi (SSRF, Path Traversal, DoS vb.)
   - Yeniden üretim adımları veya kavram kanıtlama (PoC) kodu
   - Etkilenen kütüphane bileşenleri veya fonksiyonlar
3. **Yanıt Süresi:** Bildirimlere en geç 48 saat içinde ilk yanıt verilir.
4. **Düzeltme ve Yayınlama:** Güvenlik açığı doğrulandıktan sonra bir yama hazırlanır, sürüm yayınlanır ve katkı veren araştırmacıya teşekkür edilir.
