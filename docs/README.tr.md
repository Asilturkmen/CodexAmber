# CodexAmber · Windows’ta Codex CLI mesajlarını renklendirme

CodexAmber, **OpenAI Codex CLI’da gönderdiğin mesajları** koyu bir zemin üzerinde kalın kehribar rengiyle ve **❯** işaretiyle gösterir. Uzun bir yanıtın veya derleme kaydının içinde son sorunu kolayca bulabilirsin. Codex’in yanıtları normal rengini korur.

<p>
  <a href="https://asilturkmen.com/"><img src="asilturkmen.svg" height="40" alt="Asil Türkmen’in projeleri · asilturkmen.com"></a>
  &nbsp;
  <a href="https://buymeacoffee.com/turkmenasil"><img src="buy-me-a-coffee.png" height="40" alt="Asil’e kahve ısmarla"></a>
</p>

[English](../README.md) · [Önce ve sonra](#codex-cli-önce-ve-sonra) · [Kurulumu geri al](#resmî-codexe-geri-dön)

## CodexAmber’ı tek mesajla kur

**Windows x64 gerekiyor.** Aşağıdaki kutunun sağ üstündeki kopyalama düğmesine bas. Metni kurulum yapacağın bilgisayarda çalışan **Codex sohbetine** yapıştır ve gönder.

```text
https://github.com/Asilturkmen/CodexAmber adresinden bu Windows x64 bilgisayara CodexAmber kur.
INSTALL.md dosyasını oku, betikleri incele ve tam kurulumu benim için çalıştır.
Eksik araçları kur, resmî Codex'i koru, Amber'ı varsayılan codex yap ve otomatik
güncellemeleri aç. Derleme bitene kadar bekle. Renkleri, komutları ve görevi doğrula.
Sonunda hangi uygulamayı yeniden açmam gerektiğini söyle.
```

![Metni Codex’e yapıştır, kurulumu onayla, terminali yeniden aç](setup-tr.svg)

Codex [kurulum rehberini](../INSTALL.md) takip eder. Windows ya da Codex izin isterse işlemi inceleyip onayla. İlk derleme onlarca dakika veya daha uzun sürebilir. Derleme için en az **30 GiB boş alan** gerekiyor. Eksik geliştirme araçları için ayrıca yer gerekebilir.

**Ne kurulacak?** CodexAmber, [OpenAI Codex](https://github.com/openai/codex) kaynak kodundan bilgisayarında derlenen bağımsız ve imzasız bir CLI sürümüdür. Tam kurulum eksik araçları yükler, Windows kullanıcı PATH sırasını düzenler ve güncelleme görevi oluşturur. Mevcut resmî program yerinde kalır. Amber, normal Codex gibi projelerine ve Codex profiline erişebilir.

## Codex CLI önce ve sonra

![Solda resmî Codex, sağda aynı mesajın Amber görünümü. Yanıt rengi iki tarafta aynı.](comparison.svg)

*Görseli Windows’ta iki sürümle yaptığımız [çevrimdışı terminal testindeki](../tests/probe.py) renk ve yazı biçimlerine göre hazırladık. Kullandığın yazı tipi ve terminal paleti görünümü etkileyebilir.*

1. Kurulum bitince terminal uygulamasını tamamen kapatıp yeniden aç. Editörün içindeki terminali kullanıyorsan editörü de yeniden başlat.
2. `codex` veya `codex-amber` yaz. Kısa bir mesaj gönder.
3. Konuşma geçmişinde kendi mesajının başında **❯** işareti, koyu kahverengi zemin ve kalın sarı yazı görmelisin. Yazı alanı ve yanıtlar eski görünümünü korur.

Bu özellik terminaldeki Codex CLI için geçerli. Web, masaüstü sohbet ekranı ve editörlerin sohbet panelleri kendi görünümlerini kullanır. Orca gibi bir uygulamada sabit bir Codex komutu seçiliyse tam dosya yolunu uygulamanın komut alanına yapıştır. Yolu PowerShell’de `Join-Path $env:LOCALAPPDATA 'CodexAmber\bin\codex.exe'` komutuyla görebilirsin.

## Elle kurmak istersen

Yukarıdaki mesaj **tam kurulum** yapar. Resmî sürümü varsayılan olarak kullanmaya devam etmek istersen aşağıdaki yan yana kurulum seçeneğini kullan.

| | Tam kurulum | Yan yana kurulum |
| --- | --- | --- |
| Amber’ı başlatan komut | `codex` veya `codex-amber` | `codex-amber` |
| Resmî sürüm | Korunur | Korunur |
| Otomatik güncelleme | Açık | İlk kurulumda kapalı |

<details>
<summary><strong>PowerShell komutlarını göster</strong></summary>

Windows x64 üzerinde PowerShell aç. Git yoksa `winget install --id Git.Git --exact --source winget` komutuyla kur ve PowerShell’i yeniden aç.

```powershell
git clone https://github.com/Asilturkmen/CodexAmber.git
cd CodexAmber
```

**Yan yana kurulum** için şu iki komutu çalıştır.

```powershell
.\scripts\install.ps1 -InstallPrerequisites
.\scripts\verify.ps1
```

**Tam kurulum** için şu iki komutu çalıştır.

```powershell
.\scripts\install.ps1 -InstallPrerequisites -MakeDefault -AutoUpdate
.\scripts\verify.ps1 -RequireDefault -RequireUpdates
```

Başarılı doğrulama sonunda `CodexAmber checks passed.` yazısını görürsün. Test, geçici bir profil ve bilgisayarında çalışan bir sunucu kullanır. API anahtarı gerekmez. Gerçek kullanımda Codex oturum açmanı isterse kendi hesabınla giriş yap.

Betik tekrar çalıştırıldığında önceki tercihler korunur. PATH’e hiç ekleme yapmak istemiyorsan `-NoPath` kullan. Eksik sistem araçlarının kurulmasını istemiyorsan `-InstallPrerequisites` seçeneğini çıkar.

</details>

## Güncellemeler ve güvenlik

Kurulum Git, Python 3.14 x64, Visual Studio C++ masaüstü araçları ve Windows SDK’yı kontrol eder. Eksikler WinGet ile kurulabilir. Python ortamı ve Rust araçları Amber’ın kendi klasöründe tutulur.

Bazı Windows terminalleri Ctrl+V ile yapıştırdığın metni harf harf iletir. Codex mesaj kutusunda yapıştırma algıladığında Amber [sıradaki karakterleri birlikte işler](../scripts/paste.py). Bunun için panonu okumaz.

Tam kurulumda `CodexAmber-Update` görevi Windows oturumu açılınca ve her gün **yerel saatle 10.00’da** çalışır. Daha yeni bir [kararlı sürüm](https://github.com/openai/codex/releases/latest) veya yerel güncelleyicide yeni bir Amber yaması varsa kaynak kodunu indirir, renk ve yapıştırma değişikliklerini uygular ve derler. Derleme sırasında kaynak projenin ve bağımlılıklarının kodu kullanıcı hesabında çalışır.

Dört yardımcı programın SHA-256 değerleri ve OpenAI imzaları kontrol edilir. Ana program yerel olarak derlenir. Renk testi başarısız olursa çalışan sürüm korunur. Amber açıksa yeni sürüm, tüm Amber oturumlarını kapattıktan sonraki ilk kontrolde etkinleşir. Önceki kurulum `previous` klasöründe kalır.

OpenAI kaynak kodunu değiştirirse yama uyumsuz hale gelebilir. Güncelleyici kendi betiklerini GitHub’dan otomatik çekmez. Betikleri yenilemek için güncel repoyu inceleyip tam kurulumu yeniden çalıştır.

## Sık sorulan sorular

### Codex CLI tema ayarından kendi mesaj rengimi değiştirebilir miyim?

[`/theme` komutu](https://developers.openai.com/codex/cli/slash-commands/) kodların sözdizimi renklendirmesini yönetir. CodexAmber, gönderdiğin mesajların terminal geçmişindeki görünümünü değiştirir. Bu sürümde yazı rengi kehribar (`#FFB347`), arka plan koyu kahverengidir (`#302518`). Renkler sabittir.

### Renkler modele gönderdiğim metni değiştiriyor mu?

Renkler ve simge, terminal konuşma geçmişini ekrana çizerken eklenir. [Çevrimdışı test](../tests/probe.py), mesaj ekranda birden fazla satıra yayılsa bile özgün metnin yerel sunucuya aynen ulaştığını kontrol eder.

### Varsayılan Codex komutumu değiştirmeden deneyebilir miyim?

Evet. [Yan yana kurulumu](#elle-kurmak-istersen) seçip PowerShell veya Komut İstemi’nde `codex-amber` yaz. Mevcut `codex` komutun korunur.

## Sorun giderme

| Sorun | Çözüm |
| --- | --- |
| Yazılar hâlâ aynı renkte | Terminali tamamen yeniden başlat. `codex-amber` ile aç ve mesaj gönder. `Get-Command codex -All` ile hangi programın seçildiğine bak. |
| Eksik araç hatası | [WinGet](https://learn.microsoft.com/windows/package-manager/winget/), [Git](https://git-scm.com/download/win), [Python 3.14 x64](https://www.python.org/downloads/windows/) veya [Visual Studio Build Tools](https://visualstudio.microsoft.com/downloads/) içinden eksik olanı kur. Visual Studio’da C++ masaüstü geliştirme ve Windows SDK gerekli. |
| PowerShell betik çalıştırmayı engelliyor | Kurumunun PowerShell kurallarına uy. Gerekirse yöneticinden izin al. |
| Kurulum sessizleşti | İkinci bir kurulum başlatmadan önce aşağıdaki günlükleri kontrol et. |
| Yeni sürüm beklemede | Tüm Amber oturumlarını kapat. Ayrı bir PowerShell’de `Start-ScheduledTask -TaskName CodexAmber-Update` çalıştır. |

```powershell
$base = "$env:LOCALAPPDATA\CodexAmber"
Get-Content "$base\update.log" -Tail 8
Get-Content "$base\build.log" -Tail 12
Get-ScheduledTaskInfo -TaskName CodexAmber-Update
```

## Resmî Codex’e geri dön

Repo klasöründe şu komutu çalıştır.

```powershell
.\scripts\restore.ps1
```

Bu işlem Amber’ın kullanıcı PATH kayıtlarını çıkarır ve güncelleme görevini devre dışı bırakır. Terminali yeniden başlatıp `Get-Command codex` ile kontrol et. Editörde özel bir dosya yolu seçtiysen onu da eski değerine döndür. Yerel dosyalar, Codex profili ve geliştirme araçları korunur.

## Sorun bildir

Mesajlar beklediğin gibi görünmüyorsa [GitHub’da sorun bildir](https://github.com/Asilturkmen/CodexAmber/issues/new). Terminalin adını, Windows sürümünü ve `codex-amber --version` çıktısını ekle. Örneğinde özel kod veya hesap bilgisi paylaşma.

---

Geliştiren [Asil Türkmen](https://asilturkmen.com/) · [Diğer projeler](https://asilturkmen.com/projects)

CodexAmber bağımsız bir açık kaynak projesidir. [Apache-2.0 lisansı](../LICENSE) ve [atıflar](../NOTICE).
