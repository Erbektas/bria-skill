# Handwerk-Agent

Almanya'daki tesisat, ısıtma, ısı pompası, klima, güneş enerjisi ve fayans firmaları için müşteri karşılama ajanı. Müşteriyle Almanca, Türkçe veya İngilizce yazışır; firma sahibi Türkçe veya Almanca panelden onay verir.

## Çalıştırma

```bash
cd handwerk-agent
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
OWNER_TOKEN="uzun-bir-sifre" python -m uvicorn app.server:app
```

- Müşteri sohbeti: http://127.0.0.1:8000
- Yönetim paneli: http://127.0.0.1:8000/panel (`OWNER_TOKEN` verilmezse şifre açılışta terminale yazılır)

Claude bilgisi yoksa **demo modu** açılır: sabit sorular sorar, yapay zeka kullanmaz. Gerçek ajan için:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

`ant auth login` kullanıyorsanız ayrıca `AGENT_MODE=claude` verin. API anahtarı otomatik algılanır. Diğer ayarlar: `CLAUDE_MODEL`, `CLAUDE_EFFORT` (`low` daha hızlı ve ucuz), `DATA_DIR`, `BETRIEB_JSON`.

## Ne yapar?

| Ajan | Firma sahibi |
|---|---|
| Sorunu, cihazı, hata kodunu ve iletişim bilgisini toplar, fotoğrafı okur | Kaydı ve teknisyen notunu görür |
| Boş randevu önerir | Randevuyu onaylar |
| Fiyat listesinden teklif taslağı hazırlar | Teklifi onaylayınca müşteriye gider |
| Fayans alanını ve fireyi hesaplar | Cevapsız teklifi tek tıkla hatırlatır |
| Bakım hatırlatması için izin sorar | Zamanı gelen bakımı görür ve hatırlatır |

Isı pompası, güneş enerjisi ve komple banyo için teklif çıkarmaz, bilgi toplayıp keşif randevusu önerir.

## Güvenlik kuralları

- Gaz, karbonmonoksit, yangın ve elektrik tehlikesi her mesajda yapay zekadan **önce** kodla aranır (`app/safety.py`). Müşteri sabit güvenlik metnini alır. Liste her ifadeyi yakalayamaz; sohbet, acil hattın yerine geçmez.
- Tutarları kod hesaplar. Onaylanmamış tutar müşteriye gitmez.
- Müşteri silindiğinde yazışma, fotoğraf, teklif ve randevu birlikte silinir.

## Gerçek müşteriden önce

1. `betrieb.json`: firma adı, telefon, gaz arıza hattı (`gas_notdienst`), çalışma saatleri, tatiller (`geschlossen`, ör. `"2026-12-25"`) ve **fiyatlar**. Fiyatlar kontrol edilince `preise_geprueft: true`.
2. Güvenlik metinlerini ve teklif metnini bir Meister'e kontrol ettirin.
3. DSGVO: gizlilik metni, saklama süresi, Impressum ve hizmet sağlayıcılarla veri işleme sözleşmesi (AVV) için uzman görüşü alın.
4. HTTPS arkasında tek süreç olarak çalıştırın (`--workers` kullanmayın) ve `data/` klasörünü yedekleyin.

## Henüz yok

WhatsApp ve telefon bağlantısı, e-posta/SMS bildirimi, PDF teklif, fatura, takvim eşitleme ve birden fazla firma desteği.

## Test

```bash
pip install -r requirements-dev.txt && python -m pytest
```
