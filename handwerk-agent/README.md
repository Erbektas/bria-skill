# Handwerk-Agent

Almanya'daki tesisat, ısıtma, ısı pompası, klima, güneş enerjisi ve fayans firmaları için müşteri karşılama ajanı. Müşteriyle Almanca, Türkçe veya İngilizce yazışır; firma sahibi Türkçe veya Almanca panelden onay verir.

## Telefondan internete açma (Render)

1. [Render'da kur](https://render.com/deploy?repo=https://github.com/Erbektas/bria-skill/tree/claude/brave-cerf-tcpll0). Link branch'i bulamazsa: [dashboard.render.com](https://dashboard.render.com) → **New → Blueprint** → `bria-skill` → branch `claude/brave-cerf-tcpll0`.
2. İstenen değerler: `OWNER_TOKEN` (panel şifresi, en az 12 karakter), `FIRMA_NAME`, `FIRMA_TELEFON`.
3. Kurulum bitince `https://…onrender.com/panel` adresini açın, **Ayarlar**'dan bildirimleri açın ve müşteri linkini/QR kodunu alın. iPhone'da bildirim için sayfa önce ana ekrana eklenmelidir.

Ayarlar depodaki `render.yaml` dosyasındadır: Frankfurt, ücretli en küçük plan, 1 GB kalıcı disk. Branch'e gönderilen her değişiklik otomatik yayınlanır.

**Bu depo herkese açık.** Gerçek firma bilgisi ve fiyatları buraya yazmayın: `betrieb.json` dosyasının dolu halini Render'da **Environment → Secret Files** altına `betrieb.json` adıyla ekleyin. Yapay zeka için aynı yerde `ANTHROPIC_API_KEY` ekleyin.

## Bilgisayarda çalıştırma

```bash
cd handwerk-agent
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
OWNER_TOKEN="en-az-12-karakter" python -m uvicorn app.server:app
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
| Yeni kayıt, randevu, teklif veya acil durumu bildirir | Telefonuna kişisel bilgi içermeyen bildirim alır |
| Bakım hatırlatması için izin sorar | Zamanı gelen bakımı görür ve hatırlatır |

Isı pompası, güneş enerjisi ve komple banyo için teklif çıkarmaz, bilgi toplayıp keşif randevusu önerir.

## Güvenlik kuralları

- Gaz, karbonmonoksit, yangın ve elektrik tehlikesi her mesajda yapay zekadan **önce** kodla aranır (`app/safety.py`). Müşteri sabit güvenlik metnini alır. Liste her ifadeyi yakalayamaz; sohbet, acil hattın yerine geçmez.
- Tutarları kod hesaplar. Onaylanmamış tutar müşteriye gitmez.
- Müşteri silindiğinde yazışma, fotoğraf, teklif ve randevu birlikte silinir.

## Gerçek müşteriden önce

1. `betrieb.json`: firma adı, telefon, gaz arıza hattı (`gas_notdienst`), çalışma saatleri, tatiller (`geschlossen`, ör. `"2026-12-25"`) ve **fiyatlar**. Fiyatlar kontrol edilince `preise_geprueft: true`.
2. Güvenlik metinlerini ve teklif metnini bir Meister'e kontrol ettirin.
3. DSGVO: gizlilik metni, saklama süresi, Impressum (`impressum_url`, `datenschutz_url`) ve hizmet sağlayıcılarla veri işleme sözleşmesi (AVV) için uzman görüşü alın.
4. HTTPS arkasında tek süreç olarak çalıştırın (`--workers` kullanmayın) ve `data/` klasörünü yedekleyin.

## Henüz yok

WhatsApp ve telefon bağlantısı, e-posta/SMS, PDF teklif, fatura, takvim eşitleme ve birden fazla firma desteği.

## Test

```bash
pip install -r requirements-dev.txt && python -m pytest
```
