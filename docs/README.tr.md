# CodexAmber

**Windows x64** · [English](../README.md)

CodexAmber, **Codex CLI**’da mesajlarını **kalın ve kehribar renginde** gösterir. Böylece uzun sohbetlerde kendi sorularını kolayca bulursun. Yanıtların rengi değişmez. Ctrl+V ile uzun metinleri de daha hızlı yapıştırabilirsin.

![Solda Codex CLI, sağda CodexAmber. Aynı soru Amber’da kalın ve kehribar renginde görünüyor.](comparison.svg)

## Tek mesajla kur

Aşağıdaki metni **Windows bilgisayarındaki Codex sohbetine** gönder. İlk derleme için en az **30 GiB** boş alan ayır. Derleme onlarca dakika sürebilir.

```text
https://github.com/Asilturkmen/CodexAmber projesini bu bilgisayara kur.
Betikleri incele ve INSTALL.md dosyasındaki tam kurulum adımlarını izle.
Eksik araçları kur ve resmî Codex’i koru.
codex komutuyla Amber açılsın. Otomatik güncellemeleri etkinleştir.
Derleme bitince renkleri, komutları ve güncelleme görevini doğrula.
```

![Metni Codex’e gönder, izinleri incele, terminali yeniden açıp codex yaz.](setup-tr.svg)

Kurulum bitince terminali yeniden aç ve `codex` yaz.

CodexAmber bağımsız bir projedir. [Kurulum](../INSTALL.md) imzasız bir sürümü bilgisayarında derler, kullanıcı PATH ayarını değiştirir ve düzenli güncelleme kontrolü ekler.

<details>
<summary><strong>Tema önizlemesi · Geliştirme aşamasında</strong></summary>

![Aynı mesaj Amber temasında kehribar, Ocean temasında açık mavi görünüyor.](themes.svg)

`/ambertheme` henüz yayımlanmadı. [Önizlemede](maintenance.md#preview-the-editor) sohbetlerini değiştirmeden beş temayı, özel renkleri ve simgeleri deneyebilirsin.

</details>

<details>
<summary><strong>Resmî Codex’e geri dön</strong></summary>

PowerShell’de repo klasöründen `.\scripts\restore.ps1` komutunu çalıştır ve terminali yeniden aç. Codex profilin korunur.

</details>

---

[Asil Türkmen](https://asilturkmen.com/) · [Sorun bildir](https://github.com/Asilturkmen/CodexAmber/issues/new) · [Bakım rehberi](maintenance.md) · [Apache 2.0](../LICENSE) · [Atıflar](../NOTICE)

<p>
  <a href="https://asilturkmen.com/"><img src="asilturkmen.svg" height="40" alt="Asil Türkmen’in projeleri"></a>
  &nbsp;
  <a href="https://buymeacoffee.com/turkmenasil"><img src="buy-me-a-coffee.png" height="40" alt="Asil’e kahve ısmarla"></a>
</p>
