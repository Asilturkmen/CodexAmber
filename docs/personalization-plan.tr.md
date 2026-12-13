# CodexAmber kişiselleştirme planı

**Durum** · 13 Aralık 2026 · Geliştirme dalı `feat/personalization` · Başlangıç `0fce956` · Windows x64

## Bu konuşmaya döndüğümüzde

**“Başla”** demek yeterli. Bu dosyayı ve o günkü Git durumunu oku. Önce A aşamasındaki testleri yaz, ardından B–F sırasıyla ilerle. Her aşamanın sonunda tamamlanan kutuları işaretle, test sonucunu ve kalan ilk adımı en alttaki devir kaydına yaz. Bir sonraki oturumda tamamlanmış işleri tekrarlama.

**Hedef** · Kullanıcı `codex-amber settings` çalıştırıp renk, arka plan, yazı biçimi ve simge seçebilsin. Sonucu menüde anında görsün. Kaydedince sonraki Amber oturumlarında, tüm projelerde aynı görünümü kullansın. Ayar değiştirmek için derleme, ağ bağlantısı veya yönetici izni gerekmesin.

Aşağıdaki teknik tercihler uygulamaya başlayabilmek için önerilen varsayımlardır. Sürüm etiketi ve yayın tarihi kararlaştırılmadı. Çalışan istemciyi bir kez yeni yama ile derlemek gerekir. Bu plan tek başına yayın ya da aktif kurulumu değiştirme talimatı vermez.

## 1. Kullanıcı deneyimi

1. PowerShell veya CMD içinde `codex-amber settings` yaz. Hesaba giriş yapmadan yerel menü açılsın.
2. Yukarı ve aşağı ile satır seç. Sağ ve sol ile hazır değerleri değiştir. Enter ile özel renk veya simge gir. Düzenleme sırasında Esc yalnız o alanı geri alsın.
3. Önizlemede örnek bir kullanıcı mesajı, taşan ikinci satır ve normal bir yanıt görünsün. Geçerli her değişiklikte örnek yeniden çizilsin. Kullanıcının gerçek sohbetleri okunmasın.
4. **Kaydet** seçimleri diske yazar. **İptal** değişiklikleri atar. **Varsayılana dön** taslağı Amber’a çevirir, kullanıcı kaydedene kadar diske dokunmaz. Kaydedilmemiş değişiklikle çıkarken onay göster.
5. Kaydedince “Yeni bir Codex oturumunda geçerli olacak” bilgisini göster. Açık konuşmayı kapatma, geçmişi yeniden yazma. İlk sürümde canlı önizleme menü içindedir.
6. Dar terminalde yatay taşma yerine tek sütun ve kısa örnek kullan. Ctrl+C, hata ve normal çıkışta renkleri, imleci ve terminal modunu geri yükle. Etkileşimli konsol yoksa beklemeden anlamlı hata ver.

```text
CodexAmber                                      Görünüm
  Tema                 ‹ Ocean ›
› Yazı rengi             #78D9FF
  Arka plan              #102934
  Kalın                  Açık
  İtalik                 Kapalı
  Simge                  ❯

  ❯ Bu değişikliği kısaca özetler misin?
    İkinci satır burada hizalanır.
  • Kullanıcı mesajları daha kolay ayırt ediliyor.

  [Kaydet]   [Varsayılana dön]   [İptal]
```

**Kapsam** · Yalnız gönderilmiş, klavyeyle yazılmış kullanıcı mesajlarının terminal geçmişindeki görünümü değişir. Giriş alanı, asistan, araç çıktısı, kod bloklarındaki kopyalanan metin, sesli mesajlar, bildirimler, model ve sunucuya gönderilen içerik korunur. Web ve masaüstü sohbet arayüzleri, proje bazlı profiller, tema mağazası ve çalışan oturuma anlık tema yükleme sonraya kalır.

## 2. Tema ve ayar sözleşmesi

Önerilen ilk paletler aşağıda. Beşi de varsayılan olarak kalın, düz ve `❯` simgeli. Amber mevcut görünümle birebir aynı olmalı.

| Tema | Yazı | Zemin |
| --- | --- | --- |
| Amber | `#FFB347` | `#302518` |
| Ocean | `#78D9FF` | `#102934` |
| Matrix | `#76F7A2` | `#10291D` |
| Sakura | `#FFB4D2` | `#351F2D` |
| Dracula | `#BD93F9` | `#282A36` |

**Konum** · `%LOCALAPPDATA%\CodexAmber\settings.json`. Bu dosya `bin`, `previous`, `build` ve `updater` dışında kalır. Resmî Codex’in `config.toml` dosyasına ve proje dizinlerine yazılmaz. İlk açılışta dosya oluşturmak gerekmez.

```json
{
  "schema_version": 1,
  "foreground": "#FFB347",
  "background": "#302518",
  "bold": true,
  "italic": false,
  "marker": "❯"
}
```

- Tema seçilince yukarıdaki somut değerleri taslağa kopyala. Bir alan değişirse diğer seçimleri koru. Kayıtlı değerler bir paletle eşleşirse adını göster, aksi halde “Özel” göster. Böylece tema adı ve değerler arasında çelişki oluşmaz.
- Renkler tam altı haneli `#RRGGBB` biçiminde kaydedilir. Girişte küçük harf veya eksik `#` kabul edilebilir. Arka plan için JSON `null` terminalin varsayılan zeminidir. Bu seçim terminal penceresinin opaklığını değiştirmez. Aynı yazı ve zemin rengini reddet, düşük kontrastı önizlemede uyar.
- Kalın ve italik birbirinden bağımsızdır. İkisi de kapalıysa yazı normal görünür. Terminal italik desteklemiyorsa metin yine okunabilsin.
- Simge seçenekleri `❯`, `➜`, `◆`, `⚡` ve özel giriş. Tek görünür grafem ve bir veya iki terminal hücresi kabul et. Boşluk, satır sonu, sıfır genişlik, kontrol karakteri, ANSI kaçışı ve çift yönlü metin denetimlerini reddet. Özel simgeyi komut satırına ekleme.
- UTF-8 ve en fazla 4 KiB. Dosya yoksa Amber kullan. Hatalı JSON, geçersiz tür, bilinmeyen şema veya okunamayan dosyada oturumu engellemeden Amber’a dön. Menü sebebi açıklasın. Bozuk ya da gelecekteki şemaya ait dosyanın üzerine sessizce yazma.
- Kaydederken aynı dizinde geçici dosya kullan, doğrula ve atomik değiştir. Açılışta okunan içerik başka menüden değiştiyse yeniden yükleme öner. Yazma hatasında eski dosya geçerli kalmalı. Başarılı kayıttan önce başarı mesajı verme.

## 3. Uygulama sırası

### A · Başlangıç ve testler

- [x] Çalışma dizininin CodexAmber olduğunu doğrula. `git status --short --branch` ve `git log -1 --oneline` ile değişiklikleri kontrol et. Başlangıçtan beri değişen dosyaları incele. Kullanıcı değişikliklerini koru. Geliştirme için önerilen dal `feat/personalization`.
- [x] Mevcut testleri çalıştır. Plan hazırlanırken 13 birim testi vardı. Yeni sayıdan çok hangi davranışların geçtiğini kaydet.
- [x] İlk yeni dosyalar olarak `tests/fixtures/appearance.json` ve `tests/test_appearance.py` oluştur. Yukarıdaki Amber örneği, Ocean, normal yazı ve terminal zemini, italik, iki hücreli simge, geçersiz renk, yanlış tür, kesik JSON, yeni şema ve kaçış karakteri örneklerini ekle. Python ve Rust tarafı aynı örneklerle sınansın.
- [x] Ayrı geçici ayar klasörüyle çalışan test düzenini kur. Mevcut kullanıcının renklerini veya Windows ayarlarını test için değiştirme.

```powershell
git status --short --branch
git log -1 --oneline
py -3.14 -m unittest discover -s tests -v
.\scripts\verify.ps1 -RequireDefault -RequireUpdates
```

Son komut mevcut tam kurulumu kontrol eder. Yan yana kurulumda iki `-Require` seçeneğini çıkar.

### B · Ayar dosyası ve menü

- [x] Yeni `scripts/appearance.py` dosyasında paletleri, doğrulamayı, varsayılanları, dosya okuma ve atomik kaydı tut. Menüden ve terminal çiziminden bağımsız test et.
- [x] Yeni `scripts/settings.py` dosyasında mevcut özel Python ortamını kullan. Windows konsolunda tuş okuma, renkli önizleme, basit metin geri dönüşü ve çıkış temizliği ekle. Kullanıcı metnini yalnız doğrulandıktan sonra çiz.
- [x] Unicode için Python ve Rust’ın aynı simgeleri kabul ettiğini ortak örneklerle göster. Yeni Python paketi gerekirse sürüm ve Windows dosya özetini `scripts/requirements.txt` içinde sabitle. `install.ps1` içindeki paket kontrolünü aynı anda güncelle.
- [x] Menü çevrimdışı çalışmalı. Dosyayı yalnız Kaydet yazar. İptal, Esc, Ctrl+C, yazma hatası ve iki menünün çakışması test edilmeli.

### C · Mesaj görünümünü çalışma anında oku

- [x] [scripts/patch.py](../scripts/patch.py) şu an sabit renkleri ve kalınlığı Rust kaynağına gömüyor. Yeni `scripts/amber_style.rs` modülünü yama sırasında kaynak ağacına ekle. Mevcut TUI bağımlılıklarını kullan. Kaynak eşleşmeleri tekil değilse veya beklenen yapı değişmişse güvenli biçimde dur.
- [x] Rust tarafında ayarları ilk kullanımda bir kez oku ve süreç boyunca sakla. Her ekran çiziminde dosya okuma. Dosya yokken mevcut Amber görünümünü aynen üret. Menü ve doğrudan `bin\codex.exe` aynı dosyayı okumalı.
- [x] Yalnız `UserMessageKind::Typed` dalını biçimlendir. `tui/src/history_cell/messages.rs` içindeki `history_prompt_style`, marker, `LIVE_PREFIX_COLS`, devam satırı boşlukları ve `prefix_hyperlink_lines` birlikte ele alınmalı. Simgenin hücre genişliği + bir boşluk kadar yer ayır. Dar genişlikte taşmayı engelle. Ses ve asenkron yanıt dallarını koru.
- [x] Önceki satır stili kalın, soluk veya arka planlı olabilir. Kapalı seçeneklerde ilgili nitelikleri açıkça kaldır. `background: null` için miras alınan dolgu rengini sıfırla. Satır ve parçaların stilini tutarlı uygula. Bağlantı hedefleri, seçim, Markdown metni ve ham kopyalama korunmalı.
- [x] Yeni kaynak modülü, varsayılanlar ve simge genişlikleri için Rust testlerini geçici kaynak ağacında çalıştır. Yalnız değiştirilmiş kurulu kaynak kopyasına bağlı kalma.

### D · Komut, kurulum ve güncelleme

- [x] [scripts/launcher.ps1](../scripts/launcher.ps1) bugün tüm argümanları Amber’a geçiriyor. Yalnız `codex-amber settings` çağrısını yerel menüye yönlendir. `codex` komutunun kendisi ile `codex-amber --version`, `resume`, `exec` ve normal promptların davranışını koru. Tırnak, boşluk ve özel karakter içeren argümanları test et. Kullanıcı metnini birleştirip yeniden komut olarak çalıştırma.
- [x] Kurulumu depo klasöründen bağımsız yap. [scripts/install.ps1](../scripts/install.ps1) menü dosyalarını `%LOCALAPPDATA%\CodexAmber\settings\` altına kursun. `-NoPath` için bu dizinden doğrudan çalıştırma yolunu yaz. Özel Python ortamında `-I` kullanılırsa kardeş modüllerin güvenilir kendi konumundan yüklenmesini doğrula.
- [x] Eski yönetilen `codex-amber.cmd` dosyası yalnız bilinen içerikle eşleşirse yeni başlatıcıya yükselt. Kişinin kendi düzenlediği başlatıcıyı ezme. Taze kurulum, tekrar kurulum ve eski başlatıcıdan geçişi test et.
- [x] [scripts/update.py](../scripts/update.py) bugün yalnız upstream sürümünü karşılaştırıyor. Amber yaması için ayrı bir revizyon tanımla. Başarıyla sınanan adayın `bin\amber-build.json` dosyasında upstream sürümü ile revizyonu birlikte tut. Eski dosyasız kurulumu revizyon 0 say. Daha yeni upstream sürümünden eskiye dönme.
- [x] Aynı upstream ve eski yama revizyonunda bir kez derle. Aynı sürüm ve revizyonda yeniden derleme yapma. Renk değişikliği revizyonu değiştirmez. Bekleyen adayın adına da revizyonu ekle. Eski bekleyen paketi yanlışlıkla etkinleştirme. Geri dönüşte yürütülebilir dosya ile revizyon kaydı birlikte dönmeli.
- [x] Amber açıksa geçişi ertele. Yeni ayarlar desteklenmeden menünün yanlış başarı bildirmesini önle. Eski sürümde kalan kullanıcıya hangi oturumları kapatacağını ve kontrolü nasıl çalıştıracağını göster.
- [x] [scripts/enable-updates.ps1](../scripts/enable-updates.ps1) gerekli yama kaynakları ile test dosyalarını görev kopyasına dahil etsin. Zamanlanmış görev repo klasörüne ihtiyaç duymamalı. Eski görevler repo güncellemelerini kendiliğinden çekmediği için mevcut kullanıcılara yeni kurulum betiğini bir kez çalıştırma adımı ver.
- [x] [scripts/restore.ps1](../scripts/restore.ps1) kullanıcı ayarlarını korumalı. Resmî CLI dosyalarına, hesap bilgilerine ve mevcut görev izinlerine dokunma. Kurulumda kullanıcı `-AutoUpdate` seçmediyse yeni görev açma.

### E · Gerçek terminal ve geçiş testleri

- [x] [tests/probe.py](../tests/probe.py) şu anda yalnız sabit Amber değerini bekliyor. Adaya özel geçici ayar konumu tanımla. Öneri, yalnız çocuk test sürecinde `LOCALAPPDATA` değerini izole ederek normal dosya yolunu kullanmak. `CODEX_HOME` da ayrı kalsın. Gerçek ayarlar okunmamalı veya değişmemeli.
- [ ] SGR ayrıştırıcısında italik açma ve kapatma, kalınlığı kaldırma, varsayılan arka plan ve özel simgeyi denetle. Her test önce geçici profil hazırlar ve sonra kaldırır. Aynı derlenmiş dosyayı farklı ayarlarla başlat. Dosya özeti ve derleme zamanı değişmeden görünümün değiştiğini göster.
- [ ] Güncelleme öncesi zorunlu hızlı kontrollerde varsayılan Amber ile ondan ayırt edilebilir bir özel temayı dene. Her ikisinde de yerel sunucu mesajı birebir almalı, yanıt stili korunmalı. Ayrıntılı senaryoları geliştirme testlerinde çalıştır.
- [x] [tests/test_update.py](../tests/test_update.py) içine revizyon, eski paket, bekleyen aday, yeniden kurulum ve geri dönüş senaryoları ekle. Ayar dosyasının SHA-256 değerini her işlemden önce ve sonra karşılaştır.
- [ ] Temiz kurulumu ayrı dizinde sına. Geçici derleme yolunu kısa tut. Windows Cargo bağımlılığı uzun dizinlerde daha önce hata verdi. Kullanıcının çalışan kurulumunu doğrulama bitmeden değiştirme.

| Senaryo | Geçme ölçütü |
| --- | --- |
| Ayar dosyası yok | Mevcut sarı, kalın, koyu zeminli `❯` görünümü birebir korunur |
| Beş hazır tema | Her birinin gerçek gönderilmiş satır renkleri paletle eşleşir |
| Özel HEX, normal ve italik | İlk satır, devam satırı ve işaret tutarlı. Asistan yanıtı etkilenmez |
| Terminal zemini | Eski kahverengi ya da Codex’in gri dolgusu kalmaz |
| `⚡`, Türkçe, uzun satır, dar ekran | Devam satırı doğru hizalanır. Metin kesilmez, kopyalanan metin aynı kalır |
| Bozuk dosya, yanlış tür, kaçış, yeni şema | Oturum açılır, Amber’a döner. Menü açıklama verir ve dosyayı izinsiz değiştirmez |
| İptal, eşzamanlı düzenleme, salt okunur dosya | Eski dosya korunur, hata başarı olarak gösterilmez |
| Bir kez derleme, iki farklı görünüm | Aynı çalıştırılabilir dosya yeni oturumda yeni ayarı uygular |
| Eski Amber ve aynı upstream sürümü | Yeni yama bir kez derlenir. Sonraki kontrolde tekrar derlenmez |
| Amber açık, güncelleme hazır | Çalışan oturum korunur. Sonraki uygun kontrolde yeni sürüm ve mevcut ayarlar birlikte çalışır |
| Güncelleme veya etkinleştirme hatası | Önceki sürüm ve ayar dosyası korunur |
| Kurulum klasörü taşındı veya checkout silindi | Menü, iki başlatma yolu ve güncelleme görevi bağımsız çalışır |
| Orca, CMD ve PowerShell | Menüden kaydedilen görünüm doğrudan exe ve iki komutla açılan yeni Amber oturumlarında görünür |

### F · Belgeler ve tamamlanma

- [x] [README.md](../README.md), [Türkçe rehber](README.tr.md), [INSTALL.md](../INSTALL.md) ve [bakım rehberi](maintenance.md) güncellensin. En üstteki tek prompt korunsun. Ajan doğrulaması mevcut kişisel seçimleri sıfırlamasın.
- [x] Menüye nasıl girildiğini, kaydetme ile iptal farkını, yeni oturum gereksinimini, eski kurulumdan geçişi ve sıfırlamayı örnekle. Amber ile Ocean’ı aynı mesajda gösteren, gerçek terminal testiyle eşleşen bir görsel ekle.
- [x] Güncelleme görevinin kopyasını ayrı test kurulumunda doğrula. PATH, hesap, kurulu resmî Codex ve kişisel ayarların beklenmedik biçimde değişmediğini kontrol et.
- [x] Son raporda geçen testleri, hangi ortamlarda denendiğini, sınırlamaları ve bekleyen yayın kararını yaz. Sürüm adı önerisi `v1.0`. Bu, OpenAI CLI sürümünden bağımsız bir proje etiketi. Yayın kararı ayrıca verilecek.

## 4. Süre ve çalışma düzeni

| İş | Tahmini aktif çalışma |
| --- | --- |
| A · Başlangıç, veri sözleşmesi ve test örnekleri | 15–25 dk |
| B · Menü, ayar dosyası ve önizleme | 40–70 dk |
| C · Rust görünümü ve simge hizalama | 30–60 dk |
| D · Kurulum ve eski sürümden geçiş | 30–50 dk |
| E–F · Gerçek terminal, hata senaryoları ve belgeler | 35–65 dk |

**Planlama tahmini** · Yaklaşık 2,5–4,5 saat aktif çalışma. İlk çalışan örnek daha erken görülebilir. Derleme ve indirme süreleri ayrıca değişir. Bu makinedeki önceki temiz derleme yaklaşık 19 dakika sürdü. C aşaması hazır olur olmaz ayrı test derlemesini başlat, beklerken D ve E’nin bağımsız parçalarını tamamla. Upstream değişiklikleri veya ikinci bir derleme süreyi uzatabilir.

## 5. Devir kaydı

- **Sohbet kısayolu** · `/ambertheme` yerel komut listesinde beş hazır temayı açar. Enter seçilen paletin tüm değerlerini kaydeder ve çalışan süreçteki stili yeniler. Esc kaydetmez. Haricî menüdeki düzenlemeler yeni oturumda uygulanır. Bu ekleme, ilk plandaki yalnız başlangıçta okuma kararını sohbetten seçim için günceller.
- **Kısayol testleri** · Gerçek komut ayrıştırıcısı, tema değiştirme, dosya çakışması ve geçersiz dosya testleri geçti. Ayrı bir test arayüzünde Ocean seçilince menü tekrar açıldığında seçim korundu. Tam CLI derlenince `tests/probe.py <exe> --ambertheme --wrap` ile sohbet içinde doğrula.

- **Tamamlanan** · Yerel feat/personalization dalında menü, ayar dosyası, Rust görünüm yaması, yerel başlatıcı, kurulum, güncelleyici ve rehberler hazır. Önizleme için proje kökünde `.\preview.cmd` çalıştır. Bu komut `build/preview-settings.json` kullanır.
- **Sonraki adım** · Tam derlemenin güvenlik engelini güvenli biçimde çözmeden yayımlama. Ardından gerçek CLI üzerinde docs/maintenance.md içindeki örnekleri ve kurulum geçişini tamamla.
- **Doğrulama** · 28 Python testi, 2 bağımsız Rust testi ve ortak örnekler geçti. Aynı Rust test programı beş paleti, özel renkleri, biçimleri, simgeleri ve geri dönüşleri okudu. Windows konsolunda menü kaydetme, iptal, Ctrl+C, özel argüman aktarımı ve eski başlatıcının korunması geçti. CMD ve PowerShell önizlemesi, güncelleyici kopyasının temiz kaynağa uygulanması ve önceki CLI ile izole Amber testi geçti.
- **Bekleyen** · Defender, getrandom 0.4.2 için oluşturulan geçici build-script-build.exe dosyasını Trojan:Win32/Cloxer olarak engelledi. Olay kaydında dosya çalışmamış ve tehdit etkin değildi. Paket özeti kilitle eşleşti, yanlış alarm doğrulanmadı. Tam CLI, özel SGR stilleri, Orca, canlı kurulum ve güncelleme geçişi uçtan uca doğrulanmadı. Güvenlik ayarları değiştirilmedi.
- **Yayın** · Kişiselleştirme `feat/personalization` dalında. Aktif kurulum değiştirilmedi. Sürüm etiketi ve `main` dalına geçiş tam doğrulamayı bekliyor.
