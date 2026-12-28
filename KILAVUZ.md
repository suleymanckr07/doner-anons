# Döner Köşesi Anons – Kurulum ve Kullanım Kılavuzu

Yazdığınız metni ve hazır anons şablonlarını Türkçe kadın sesiyle okuyan Windows uygulaması.
Örnek: şablon `* nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi.`, numara `45` →
"ding-dong… 45 nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi."

## 1. Kurulum

1. `DonerAnons-Kurulum-1.0.0.exe` dosyasını kasadaki bilgisayara kopyalayıp çift tıklayın.
2. Windows "Bilgisayarınız korundu" (SmartScreen) uyarısı gösterirse **Ek bilgi → Yine de çalıştır** deyin.
   Program imzasız olduğu için bu uyarı normaldir.
3. Kurulumda "Masaüstü simgesi" ve isterseniz "Windows açılınca otomatik başlat" seçin.
4. Kurulum bitince program açılır. Hoparlörün bağlı ve sesinin açık olduğundan emin olun.

Kurulum istemezseniz `DonerAnons-Tasinabilir.zip` dosyasını bir klasöre açıp `DonerAnons.exe`'yi çalıştırabilirsiniz.

Gereken: Windows 10 veya 11 (64 bit). Ekran kartı gerekmez. Varsayılan kadın sesi için internet gerekir
(internetsiz kullanım için 5. bölüme bakın).

## 2. Anons yapmak (Anons sayfası)

1. Üstten şablonu seçin (veya klavyede **F1–F9**).
2. Kutuya numarayı yazın (klavyeden ya da sağdaki tuş takımından). Harf ve metin de yazabilirsiniz: `12A`, `Ahmet Bey`.
3. **Enter**'a basın ya da **Anons Et**'e tıklayın.

- **Tekrar Oku**: son anonsu yeniden okur.
- **Durdur** veya **Esc**: çalan anonsu keser.
- **Son anonslar** listesinde bir satıra çift tıklarsanız o anons yeniden okunur.
- Arka arkaya birkaç numara girerseniz sırayla okunur.

## 3. Şablon eklemek ve düzenlemek (Şablonlar sayfası)

- **+ Yeni** ile şablon ekleyin, **Adı** ve **Metin** kutularını doldurun. Değişiklikler kendiliğinden kaydedilir
  ve Anons sayfasında hemen görünür.
- Metinde `*` olan yere anons sırasında yazdığınız numara/metin gelir.
- Birden fazla `*` kullanabilirsiniz: `Sayın *, * nolu siparişiniz hazırdır.` → anons sayfasında iki kutu çıkar.
- Gerçekten "yıldız" okunsun isterseniz `\*` yazın.
- **Dene** ile şablonu örnek bir değerle dinleyin. **Kopyala**, **Sil** düğmeleri ve listede sürükle-bırak ile sıralama vardır.
- İlk 9 şablon F1–F9 tuşlarına sırayla bağlıdır.

Örnek şablonlar:
- `* nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi.`
- `* numaralı paket siparişiniz hazırdır. Afiyet olsun.`
- `Değerli misafirlerimiz, mutfağımız yarım saat sonra kapanacaktır.` (yıldızsız, olduğu gibi okunur)

## 4. Serbest Metin

İstediğiniz metni yazıp **Seslendir** (Ctrl+Enter) deyin. "Anons gibi oku" seçiliyse ding-dong ve tekrar ayarları
uygulanır. **WAV kaydet** ile sesi dosya olarak kaydedebilirsiniz (ör. sosyal medya veya telefon karşılaması için).

## 5. İnternet kesilirse: Önden hazırla

Her anons ilk okunuşta bilgisayara kaydedilir; aynı anons bir daha istendiğinde internetsiz ve beklemeden çalar.
Bunu önceden yapmak için:

1. **Şablonlar** sayfasında şablonu seçin.
2. **Önden hazırla** bölümünde aralığı girin (ör. 1 – 300) ve **Hazırla**'ya basın.
3. Çubuk dolunca bu numaralar internet olmasa da aynı kadın sesiyle okunur. Hazırlık sürerken anons yapmaya devam edebilirsiniz.

Hazırlanmamış bir metin internetsiz istenirse ve Ayarlar'da "İnternet yoksa Windows sesiyle oku" açıksa, Windows'un
kendi Türkçe sesiyle okunur. Windows'ta Türkçe yalnız erkek ses (Tolga) vardır; kurulu değilse:
**Ayarlar → Saat ve dil → Konuşma → Ses ekle → Türkçe**.

Not: Ses, hız veya ses motorunu değiştirirseniz hazırlanan kayıtlar yenisiyle değişir; hazırlığı tekrarlayın.

## 6. Ayarlar

- **Konuşma hızı**: -%50 ile +%50 arası. Kalabalık ortamda %-5 ile %-10 daha anlaşılır olabilir.
- **Ses seviyesi**: %200'e kadar yükseltilebilir (çok yükseltince cızırdayabilir).
- **Ding-dong**, **Anons tekrarı** (1–5 kez) ve **Tekrarlar arası** süre.
- **Sesi dene**: o anki ayarlarla örnek anons okur.
- **Önbelleği temizle**: saklanan bütün sesleri siler.

### Ses motorları

| Motor | Ses | Ne ister | Not |
|---|---|---|---|
| **Microsoft Emel** (varsayılan) | Kadın, çok doğal | İnternet | Ücretsiz, anahtar gerekmez. Microsoft'un resmî olmayan uç noktası; bir gün çalışmazsa aşağıdakilerden birine geçin. |
| Google Cloud | Kadın (Wavenet A/C/D, Chirp3 HD) | Google Cloud API anahtarı | Aylık ücretsiz kota, sonrası ücretli. Cloud Console'da "Cloud Text-to-Speech API" açılmalı. |
| Google Gemini | Kadın (Kore, Leda, Aoede…) | Gemini API anahtarı (AI Studio) | Çok doğal; her anons birkaç saniye sürer, ücretsiz katmanda günlük sınır var. |
| Microsoft Azure | Emel (resmî) | Azure Speech anahtarı + bölge | Aylık ücretsiz kota. |
| VoxCPM2 | Kadın (çekici spiker, belgesel hanım) | En az 4 GB NVIDIA ekran kartı | `voxcpm2-turkce-ses-tasarimi` programı açık olmalı (baslat.bat). İlk okuma 5–15 sn; önden hazırlamayla sorun olmaz. |
| Windows sesi | Erkek (Tolga) | Hiçbir şey | Tamamen çevrimdışı yedek. |

Anahtar gereken motorlarda anahtarı **Ayarlar → Ses motoru** altındaki kutuya yapıştırın. Anahtarlar yalnız bu
bilgisayardaki ayar dosyasında durur.

## 7. Dosyalar nerede?

- Ayarlar ve şablonlar: `%APPDATA%\DonerAnons\ayarlar.json` (başka bilgisayara kopyalayarak şablonları taşıyabilirsiniz)
- Saklanan sesler: `%LOCALAPPDATA%\DonerAnons\onbellek\`

## 8. Sorun giderme

- **Ses gelmiyor**: Windows ses düzeyini ve doğru hoparlörün seçili olduğunu kontrol edin; Ayarlar'da **Sesi dene**.
- **"Microsoft ses servisine ulaşılamadı"**: internet bağlantısını kontrol edin. Sorun sürerse önden hazırladığınız
  numaralar yine çalışır; kalıcı çözüm için Google Cloud veya Azure motoruna geçin.
- **Anahtar kabul edilmedi**: anahtarı yeniden kopyalayın; Google'da ilgili API'nin açık olduğundan emin olun.
- **Kaldırmak**: Ayarlar → Uygulamalar → "Döner Köşesi Anons" → Kaldır.

## Geliştirici notu

Kaynak kod Python + PySide6 (Qt). Çalıştırmak için: `pip install -r requirements.txt`, ardından `cd app && python main.py`.
Testler: `cd app && python -m pytest ../tests`. Windows kurulum dosyası GitHub Actions'ta (`.github/workflows/build.yml`)
otomatik üretilir. Yeni ses motoru eklemek için `app/doner_anons/engines.py` içinde `Engine` sınıfından türetip
`ENGINES` listesine ekleyin.
