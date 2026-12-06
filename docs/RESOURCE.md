# DJI Goggles N3 — RF / SDR / Video-In Araştırma Kaydı

**Durum:** Devam ediyor — analog video girişi henüz doğrulanmadı  
**Araştırma tarihi:** 2026-12-06  
**Hedef:** Goggles N3 donanımında analog FPV video alma olasılığını, firmware değiştirmeden ve öncelikle salt-okunur incelemeyle araştırmak.

## 1. Yönetici özeti

N3 üzerinde DJI'ye özel `/dev/dji_video_in` karakter aygıtı ve buna karşılık gelen `dji_video_in` platform sürücüsü bulunuyor. Kernel açılış kaydı aygıtın başarıyla probe edildiğini gösteriyor. DJI HAL yapılandırması bu aygıtı `duss_hal_attach_video_in` / `duss_hal_detach_video_in` işlevleriyle bağlıyor.

Bu bulgular, özel bir video giriş yolunun mevcut olduğunu kanıtlar; ancak girişin **analog CVBS/PAL/NTSC** olduğunu kanıtlamaz. Aygıt, S2 RF zincirinden gelen dijital görüntüyü display/compositor katmanına taşıyan bir ara katman da olabilir. Bu iki olasılık henüz ayrıştırılamadı.

Araştırmada ayrıca S2 ile ilişkili bulk uçları ve SDR günlük/dump yapılandırmaları görüldü. Bunların hiçbiri tek başına canlı IQ/ADC/FFT örnek akışı bulunduğunu kanıtlamıyor.

## 2. Doğrulanmış bulgular

### 2.1 Platform ve firmware

- Cihaz kayıtlarında Linux kernel: `5.4.123-rt59`.
- Platform/SoC tanımlayıcısı: `e3t_zv300`.
- Modem firmware dizini: `/vendor/modem_firmware/sparrow2/`.
- Bu dizinde `ap.img`, `cp.img`, `dsp.img`, `l1c.img`, `scp.img`, `rf_nvram.bin`, `cp_nvram.bin` ve `amt.bin` gibi dosyalar raporlandı.
- Sparrow2 firmware adı ile teardown'da görülen S2 RF bileşeninin aynı donanım/ürün adı olduğu henüz kesinleştirilmedi.

### 2.2 `dji_video_in` aygıtı

Kanıt dosyaları:

- `app/state/evidence/2026-12-06_01-18-12/dev_rf_video.txt`
- `app/state/evidence/2026-12-06_01-18-12/video__misc_names.txt`
- `app/state/evidence/2026-12-06_01-18-12/video__dmesg_video.txt`
- `app/state/evidence/2026-12-06_01-18-12/amt_proto__bulk_cfg.txt`
- `app/state/evidence/2026-12-06_01-18-12/video__v4l_names.txt`

Doğrulananlar:

- `/dev/dji_video_in`: karakter aygıtı, major 10 / minor 121.
- `/sys/class/misc/dji_video_in`: aynı aygıtın misc sınıfı kaydı.
- Kernel logu: `video_in device probe success`.
- HAL yapılandırması: `/dev/dji_video_in` için `duss_hal_attach_video_in` ve `duss_hal_detach_video_in`.
- Ayrı DJI aygıtları: `/dev/dji_vtx` (major 10 / minor 0) ve `/dev/dji_display` (major 10 / minor 123).
- Bu nedenle `dji_video_in`, standart V4L2 `/dev/video*` düğümlerinden ayrı, DJI'ye özel bir karakter aygıtıdır.

**Henüz bilinmeyen:** Sürücünün fiziksel kaynağı, veri formatı, desteklediği standartlar, ioctl sözleşmesi ve S2/display zinciriyle bağlantısı.

### 2.3 V4L2 aygıtlarıyla ayrım

`/dev/video1`–`/dev/video20` düğümleri V4L2 major 81 altında listeleniyor. İsimleri `rin`, `yin`, `bout*`, `sideband*`, `cout*`, `yout*`, `vout*`, `hout*` ve `dout` gibi E3T görüntü pipeline adları.

Bunlar `/dev/dji_video_in` ile aynı aygıt değildir. Mevcut kanıtlarda `dji_video_in` için V4L2 `VIDIOC_*` arayüzü doğrulanmadı; bu nedenle V4L2 ioctl varsayılmamalıdır.

### 2.4 S2 / SDR iletişim uçları

Kanıt dosyası: `app/state/evidence/2026-12-06_01-18-12/amt_proto__bulk_cfg.txt`

HAL bulk yapılandırmasında aşağıdaki uçlar bulunuyor:

- `/bulk/s2`
- `/bulk/s2_sdrdump`
- `/bulk/s2_da`
- `/bulk/s2_remotefile`
- `/bulk/e3t_sys-s2_hs`

Bunlar S2/E3T iletişim ve servis uçlarının yapılandırıldığını gösterir; içlerinden hangisinin hangi veri tipini taşıdığı ayrıca kanıtlanmalıdır.

Önceki incelemede:

- `sdr_shell`, DJI ASCII/DUSS konsolu olarak tanımlandı. Normal moddaki denemelerde DUSS route/senkron gönderim hataları görüldü.
- `dji_sdrs_agent` yapılandırmasında `/dev/ttyS1` için UART log girişi ve `/bulk/s2_da`, `/bulk/s2_sdrdump` gibi dump/log yolları raporlandı.
- `sdr_dump` adı ve yapılandırması canlı IQ akışını değil, dump/crash/RAM toplama yolunu işaret ediyor; IQ olduğu doğrulanmadı.
- `test_rf.sh` incelemesi bunun spektrum taraması değil, CP durum/aging sayaç kontrolü olduğunu gösterdi.
- `commands.json` içindeki FC `cmdid 0x55`, HDVT debug komutu olarak tanımlanmıştı; RF frekans ayarı veya IQ okuma API'si olduğu kanıtlanmadı.
- `/bulk/s2` üzerinden yapılan önceki sorgu denemesi zaman aşımına uğradı.

**Sonuç:** Mevcut kanıtlarda kullanıcı alanından erişilebilen, belgelenmiş bir IQ/ADC/FFT akışı bulunamadı. Bu, donanımda böyle bir yetenek kesinlikle yok demek değildir.

### 2.5 Media service

Kanıt dosyası: `app/state/evidence/2026-12-06_01-18-12/video__media_service_json.txt`

- `liveview` destekleniyor; `max_display_fps` değeri 60.
- `hdmi_dp_in`, `wifi_cast`, `wifi_sink`, `wifi_liveview`, `dp_sink`, `uvc_only` ve `simulator` desteklenmiyor.
- Bu dosya Media service modlarını tanımlar; `dji_video_in` sürücüsünün fiziksel giriş kaynağını tanımlamaz.
- `hdmi_dp_in` desteğinin kapalı olması analog CVBS girişinin de bulunmadığını kanıtlamaz.

## 3. RF bandı ve donanım kaynakları

N3 FCC test kayıtlarında 2.4 GHz için 2402–2474 MHz ve 5 GHz için 5157–5245 MHz aralıkları listelenmiştir. Bunlar ilgili test belgelerindeki test aralıklarıdır; cihazın tüm çalışma bandını veya analog video alımını kanıtlamaz.

Harici referanslar:

- [Mads Tech — DJI Goggles N3 teardown / wiki](https://fpvwiki.co.uk/dji-goggles-n3)
- [FCC 5 GHz internal photos](https://fccid.io/SS3TKGSM24/Internal-Photos/Internal-Photos-Internal-Photo-7755380)
- [FCC 2.4 GHz internal photos](https://fccid.io/SS3-TKGSM24/Internal-Photos/Internal-Photos-Internal-Photo-7755349)

Teardown'da S2 RF yongası ve E3T bileşenleri görülüyor. Ancak S2 ile Sparrow2 isimlerinin birebir aynı parçayı veya aynı üretici/model numarasını ifade ettiği kesinleştirilmedi.

## 4. Açık sorular

1. `dji_video_in` sürücüsü hangi platform/device-tree kaynağına bağlı?
2. Aygıtın açık dosya tanıtıcısını hangi süreç tutuyor?
3. Kernel sürücüsü built-in mi, modül mü; sembol ve string bilgileri neler?
4. `dji_video_in` ile `dji_vtx`, `dji_display`, `dji_disp_consumer` arasında doğrudan bağlantı var mı?
5. `dji_video_in` için tanımlı ioctl numaraları, veri yapıları veya format tanımları var mı?
6. S2 bulk uçlarından herhangi biri belgelenmiş canlı video, IQ veya spektrum verisi taşıyor mu?
7. RF ön uç donanımı analog video standardı (CVBS/PAL/NTSC) destekliyor mu, yoksa yalnızca DJI dijital RF alımı mı yapıyor?

## 5. Önerilen iş akışı

### Aşama 1 — Cihazdan salt-okunur doğrulama

**Script hazır:** `app/tools/probe_n3_video_in_phase1.py`. Aşağıdaki komutların
tamamını `probe_n3_video.py` ile aynı kalıpta (önce `probe_n3_radio.py`'nin
kanıt klasörünü kullanarak) çalıştırıp `video_in_phase1__*.txt` adıyla kaydeder.

**Çalıştırıldı:** `app/state/evidence/2026-12-06_14-01-19/video_in_phase1__*.txt`
(gerçek N3 gözlük üzerinde; aynı evidence klasöründeki `proc_misc.txt`,
`media_cfg_hits.txt`, `media_service_json.txt`, `video_in_sysfs.txt` ve
`dmesg_video.txt` de bu koşuda toplandı). Bulgular:

- **driver_dir / driver_link**: `/sys/bus/platform/drivers/dji_video_in/` yalnızca
  `dji_video_in.0`'a bağlanıyor; driver symlink boş döndü (okuma yetkisi/izni
  nedeniyle olabilir, ek doğrulama gerekir).
- **device_uevent / device_modalias**: `DRIVER=dji_video_in`,
  `MODALIAS=platform:dji_video_in` — standart bir platform-driver kaydı,
  özel bir modalias/compatible ismi yok.
- **devicetree_compatible**: `*video*` içeren device-tree düğümlerinde
  `dji_video_in` için **doğrudan bir `compatible` dizesi bulunamadı**. Bulunanlar
  `video_tx@f3501000: dji,video-tx` ve `video_tx_vop_adapter` — bunlar ayrı bir
  çıkış (TX) bloğu, `dji_video_in` ile aynı düğüm değil. Yani `dji_video_in.0`
  device-tree'den değil, muhtemelen bir sürücünün (`dji_display`/
  `display_consumer`) kendi init'inde programatik olarak kaydettiği bir
  platform device. Açık soru 1'e **kısmi, negatif** yanıt: device-tree kaynağı
  yok görünüyor.
- **open_fds_dji_video_in**: boş — probe anında hiçbir process `/dev/dji_video_in`'i
  açık tutmuyordu. `dji_media_service.json`'da `hdmi_dp_in`/`uvc_only`'nin
  `supportable: false` olmasıyla tutarlı: aygıtı açacak mod zaten kapalı.
  Açık soru 2 **henüz yanıtsız** (modu tetiklemeden fd görülemez).
- **proc_modules_video_in**: boş — `/proc/modules` içinde eşleşme yok;
  `kernel_modules.txt`'nin de tek satır olmasıyla tutarlı: sürücü muhtemelen
  built-in (vmlinux'a gömülü), yüklenebilir modül değil. Açık soru 3'e
  **kısmi** yanıt.
- **duss_hal_attach_symbol_hits**: `/system/lib*`, `/system/bin`,
  `/vendor/lib*`, `/vendor/bin` üzerinde `grep -arl` ile sembol adı arandı,
  **hiçbir dosya eşleşmedi**. Bu, sembolün var olmadığı anlamına gelmez:
  üretim binary/.so'ları genelde strip edilmiş olur ve `grep` düz metin
  arıyor, sembol tablosunu değil. `dji.json`'daki (DUSS cihaz tablosu,
  `app/state/evidence/2026-12-06_14-01-19/dji_json.txt:230`) aynı isim zaten
  kaynak: `{"name": "/dev/dji_video_in", "attach": "duss_hal_attach_video_in",
  "detach": "duss_hal_detach_video_in"}`. Bu isimlendirme DJI'ın HAL cihaz
  tablosundan geliyor, tahmin değil — ama hangi `.so`'nun bu sembolü implement
  ettiği hâlâ bulunamadı. Açık soru 5 **yanıtsız**; Aşama 2'ye bakın.
- **related_dji_devices**: bu koşuda `/dev/dji_vtx` **yoktu**
  (`No such file or directory`), yalnızca `/dev/dji_disp_consumer` ve
  `/dev/dji_display` vardı. Bölüm 2.2'deki `/dev/dji_vtx` kaydı farklı bir
  koşudan (`2026-12-06_01-18-12`) geliyor ve o koşuda ayrıca 24 adet
  `v4l-subdev*`/`video1`-`video20` (`soc:cam_loader/f3000000.e3t-camera`)
  görülmüştü — bu, tam bir kamera ISP pipeline'ı olup muhtemelen **gözlük
  değil, aynı E3T SoC'u paylaşan bir hava/kamera birimine ait bir koşu**.
  `2026-12-06_14-01-19` koşusunda `/sys/class/video4linux` boştu, yani bu
  koşu gerçek N3 gözlükte yapıldı. **Önemli düzeltme:** Bölüm 2.2 ve 2.3'teki
  `/dev/video1-20` ve `/dev/dji_vtx` bulguları gözlükle aynı cihaza ait
  olmayabilir; bu iki evidence klasörü karıştırılmamalı.

**Sonuç:** Phase 1 açık soruların hiçbirini kesin kapatmadı; çoğuna kısmi/negatif
kanıt ekledi. Analog CVBS/PAL/NTSC hipotezi hâlâ **ne doğrulandı ne çürütüldü**.
Bir sonraki adım ioctl denemesi değil, **Aşama 2/3**: gerçek binary'leri çekip
(stripped de olsa path/string literal'leri ve `.dynsym`'i incelemek, sembol adı
`grep`'i değil) hangi servisin `dji_media_service.json`'daki `hdmi_dp_in` modunu
`supportable: true` yapınca aygıtı açacağını bulmak.

Elle çalıştırmak istenirse, script'in çalıştırdığı komutlar şunlardır:

```sh
echo "=== DRIVER ==="
ls -l /sys/bus/platform/drivers/dji_video_in/
readlink -f /sys/devices/platform/dji_video_in.0/driver

echo "=== DEVICE ==="
ls -l /dev/dji_video_in
cat /sys/devices/platform/dji_video_in.0/uevent
cat /sys/devices/platform/dji_video_in.0/modalias 2>/dev/null

echo "=== DEVICE TREE ==="
find /sys/firmware/devicetree/base -iname '*video*' 2>/dev/null

echo "=== PROCESS ==="
for p in /proc/[0-9]*; do
  ls -l "$p/fd" 2>/dev/null | grep dji_video_in
done

echo "=== DRIVER MODULE ==="
grep -i 'video_in' /proc/modules
```

Notlar:
- Bu komutlar bilgi okur; sürücüye veri göndermez veya ayar değiştirmez.
- `/proc/modules` içinde eşleşme olmaması sürücünün yokluğunu kanıtlamaz; sürücü kernel'e built-in olabilir.
- `find` çıktısı geniş olabilir; mümkünse sonucu dosyaya kaydet.
- Çıktılarda hassas seri numarası, kimlik veya ağ bilgisi varsa paylaşmadan önce maskele.

### Aşama 2 — Kernel sürücüsünün izini sürme

Aşama 1 sonuçlarına göre:

1. Device-tree node ve `compatible` alanlarını belirle.
2. Driver symlink, uevent ve modalias bilgisini kaydet.
3. Kernel config, `/proc/kallsyms` (erişilebiliyorsa), `/sys/kernel/debug` ve modül listesinde ilgili sürücü izlerini salt-okunur ara.
4. Firmware/kernel image veya modül dosyaları erişilebiliyorsa yerel kopya üzerinde `strings`, `nm` ve `readelf` ile incele.
5. `dji_video_in` ve ilişkili sürücülerin ioctl tabloları ile format sabitlerini kaynak/binary üzerinde ara. Aygıt üzerinde rastgele ioctl denemesi yapma.

### Aşama 3 — Süreç ve HAL bağlantısını belirleme

1. Süreç FD listesinde aygıtı açan servisi tespit et.
2. İlgili servisin init rc, config ve kütüphane bağımlılıklarını incele.
3. `duss_hal_attach_video_in` sembolünün uygulandığı kütüphane/binary'yi bul.
4. Aynı servisin `dji_vtx`, `dji_display` veya S2 bulk uçlarıyla ilişkisini kanıtla.
5. Yalnızca isim benzerliğini bağlantı kanıtı sayma; çağrı zinciri veya veri akışı bul.

### Aşama 4 — S2 veri yollarını sınıflandırma

1. Bulk uçlarının sahibi süreçleri ve açılma biçimlerini belirle.
2. Yapılandırma ve protokol tanımlarını statik olarak incele.
3. Veri formatı, mesaj başlığı ve akış yönü doğrulanmadan canlı veri çekme denemesi yapma.
4. `sdr_dump` / crash dump içeriğini IQ örneği olarak yorumlama.
5. Frekans ayarlama veya RF çalışma modu komutlarını ancak belgelenmiş komut kimliği, parametre yapısı ve geri dönüş davranışı bulunduğunda değerlendir.

### Aşama 5 — Analog video hipotezini doğrulama

Analog giriş iddiası için aşağıdakilerden en az biri ve mümkünse birden fazlası aranmalı:

- CVBS/PAL/NTSC decoder veya analog video receiver donanımının device-tree/driver kanıtı.
- Composite video standardı, sync, renk alt taşıyıcısı veya ilgili format sabitleri.
- Sürücü dokümantasyonu ya da kernel kodunda analog input formatı.
- Güvenli, belgelenmiş bir giriş kaynağı üzerinden kontrollü görüntü doğrulaması.

Sadece `dji_video_in` adının bulunması analog video desteği için yeterli değildir.

## 6. Güvenlik sınırları

Araştırma boyunca varsayılan yöntem salt-okunur inceleme olmalıdır.

**Yapılmaması gerekenler:**

- `/dev/dji_video_in`, `/dev/dji_vtx` veya diğer aygıtlara rastgele veri yazmak.
- ioctl numaralarını tahmin ederek çağrı yapmak.
- Sürücü unbind/bind, modül unload/reload veya kernel parametresi değiştirmek.
- Factory mode / engineering mode bayraklarını tekrar değiştirmek.
- Firmware, NVRAM, RF calibration veya modem partition alanlarına yazmak.
- Bilinmeyen frekans/tx/rf komutları göndermek.

Herhangi bir yazma/ayar denemesi ancak arayüz belgelenmiş, geri dönüş yöntemi hazırlanmış ve cihazın kurtarma yolu doğrulanmışsa ayrı bir deney planı olarak ele alınmalıdır.

## 7. Mevcut karar

| Konu | Durum |
|---|---|
| `dji_video_in` aygıtı mevcut | Doğrulandı |
| DJI özel karakter/misc aygıtı | Doğrulandı |
| Kernel probe başarılı | Doğrulandı |
| DJI HAL attach/detach tanımı | Doğrulandı (`dji.json` HAL cihaz tablosu) |
| Device-tree `compatible` kaydı | Yok (Aşama 1, 2026-12-06_14-01-19) |
| Aygıtı açık tutan süreç | Yok/boş (mod zaten kapalı; henüz tetiklenmedi) |
| Yüklenebilir modül mü | Hayır gibi görünüyor (built-in, Aşama 1) |
| `hdmi_dp_in`/`uvc_only` modu | Yapılandırmada kapalı (`supportable: false`) |
| `/dev/video1–20` ile aynı arayüz | Hayır; ayrı aygıtlar (farklı evidence koşusu, bkz. Aşama 1 notu) |
| S2 bulk uçları mevcut | Yapılandırmada doğrulandı |
| Canlı IQ/FFT/ADC API'si | Bulunamadı / doğrulanmadı |
| Analog CVBS/PAL/NTSC girişi | Bilinmiyor |
| `dji_video_in` kaynağı S2 RF zinciri | Bilinmiyor |
| `duss_hal_attach_video_in`'i implemente eden binary | Bulunamadı (stripped binary'lerde `grep` sembol adını göremez) |

**Öncelikli sonraki adım:** Aşama 2/3 — gerçek `/vendor`/`/system` binary ve
`.so` dosyalarını (öncelikle `dji_glasses`/`libew_gls.so`, `dji_media_server`,
`libmedia_*.so`) çekip path-literal ve `.dynsym` taraması yapmak; hangi
servisin `hdmi_dp_in`'i `true` yapınca `/dev/dji_video_in`'i açtığını
bulmak. Bu sonuçlar gelmeden ioctl, RF komutu veya firmware değişikliği
aşamasına geçilmemeli.

---
Bu belge mevcut repo kanıtlarının ve araştırma notlarının özetidir. "Bilinmiyor" olarak işaretlenen noktalar doğrulanmış sonuç gibi sunulmamalıdır.


## 8. Sparrow2 firmware imajları — header ve payload analizi

**Hedef dosyalar:** `/vendor/modem_firmware/sparrow2/` altında bulunan
`ap.img`, `cp.img`, `dsp.img`, `l1c.img`, `scp.img`.

### 8.1 Header — mevcut analiz

İmajların başındaki yapı için aşağıdaki alanlar raporlandı:

| Offset | İçerik | Durum |
|---|---|---|
| `0x00` | `IM*H` magic | Biliniyor |
| `0x04` | Sürüm: 2 | Biliniyor |
| `0x08` | Toplam dosya boyutu | Dosyaya bağlı |
| `0x0c` | `0x00940000` | Sabit olarak gözlendi |
| `0x10` | Header uzunluğu A: 224 veya 256 | İmaj varyantına bağlı |
| `0x14` | Header uzunluğu B: 384 | Sabit olarak gözlendi |
| `0x18` | Payload boyutu | Dosyaya bağlı |
| `0x1c` | Toplam dosya boyutu (tekrar) | Dosyaya bağlı |
| `0x20` | 0 | Gözlendi |
| `0x24` | 3 | Sabit bayrak olarak gözlendi |
| `0x28` | ASCII `PRAKTBIE` | Sabit 8 bayt etiket |
| `0x30` | 12 bayt deterministik, payload'a bağlı değer | Anlamı bilinmiyor |

Header uzunluğu A+B toplamına göre 608 veya 640 bayt:
- 224 + 384 = 608 = `0x260`
- 256 + 384 = 640 = `0x280`

Bu nedenle payload başlangıcı ilgili imajda `0x260` veya `0x280` olarak raporlandı. Offset `0x30`'daki 12 baytın hash, MAC, imza parçası veya başka bir kontrol değeri olduğu henüz belirlenmedi.

### 8.2 Payload — henüz çözümlenmedi

Header sonrasındaki payload yüksek entropili (yaklaşık 8.0 bit/bayt) ve doğrudan metin olarak okunamıyor. Bu gözlem payload'ın şifreli olabileceğiyle uyumludur; ancak tek başına şifreleme kanıtı değildir. Sıkıştırma, şifreleme, paketlenmiş/firmware'e özgü kodlama veya bunların birleşimi olasılıkları açık tutulmalıdır.

Şu aşamada doğrulanmamış iddialar:
- Algoritmanın AES veya belirli bir mod olduğu.
- Anahtarın cihazda bulunmadığı veya payload'ın anahtarsız çözülemeyeceği.
- Payload'ın içinde IQ/analog komut tablosu bulunduğu.
- Her dosyanın payload'ının aynı biçimde kodlandığı.

Payload içinde işlemci kodu, DSP/L1C işlevleri, konfigürasyon tabloları veya RF ile ilgili veriler bulunması olasıdır; içerik analizi yapılmadan bunların varlığı ve konumu kesinleştirilemez.

### 8.3 Önerilen güvenli analiz sırası

1. **Orijinal imajları koru:** Dosyaları değiştirmeden kopyala; her dosyanın boyutunu ve SHA-256 özetini kaydet.
2. **Header'ları karşılaştır:** Beş dosyada alanları aynı tabloya çıkar; toplam boyut, payload boyutu, header varyantı ve `0x30` alanını karşılaştır.
3. **Boyut tutarlılığını doğrula:** Header'daki toplam boyut ve payload boyutunun gerçek dosya boyutuyla ilişkisini kontrol et; padding/alignment olup olmadığını belirle.
4. **Entropiyi bölgesel ölç:** Tek bir bütün-dosya değeri yerine header ve payload'ı, ardından payload'ı sabit bloklar halinde ölç. Tekrarlanan bloklar ve dosyalar arası benzerlikleri incele.
5. **Bilinen format izlerini ara:** Payload kopyalarında yaygın sıkıştırma/firmware magic değerleri, dosya sistemi imzaları, executable/container başlıkları ve bilinen blok yapıları için salt-okunur tarama yap. Magic bulunmaması formatı dışlamaz.
6. **12 bayt alanı sınamaya al:** Beş imajda bu alanın değişimini payload değişimiyle karşılaştır. Hash/MAC/imza demeden önce aday algoritmaların çıktı uzunluğu ve değişim davranışı test edilmeli.
7. **Kod mu veri mi ayrıştır:** Mimari, endian, yükleme adresi, bölüm tablosu ve boot zinciri hakkında kanıt bulmadan payload'ı doğrudan çalıştırılabilir kod kabul etme.
8. **Anahtar/algoritma araştırması:** Yalnızca statik dosya ve mevcut firmware binary'leri üzerinde, ilgili loader/decrypt/verify fonksiyonlarının izini sür. Cihazın RF/NVRAM alanlarına yazma veya firmware flash etme.
9. **Sonuçları sınıflandır:** Her iddiayı “doğrulandı”, “kuvvetli emare”, “olasılık” veya “bilinmiyor” olarak etiketle.

**Güvenlik:** Analiz yalnızca dosyaların çevrimdışı kopyaları üzerinde yapılmalı. İmajları cihaza geri yazma, değiştirilmiş firmware başlatma veya tahmini anahtar/komutlarla cihaz üzerinde deneme yapma.

### 8.4 Bu aşamadaki karar

| Konu | Durum |
|---|---|
| Magic ve temel header alanları | Kullanıcı analizine göre çözümlendi; ham imajlarla bağımsız doğrulama bekliyor |
| Header toplam uzunluğu | 608 veya 640 bayt; dosya bazında doğrulanmalı |
| `0x30` alanının işlevi | Bilinmiyor |
| Payload yüksek entropili | Yaklaşık 8.0 bit/bayt olarak raporlandı; ölçüm yöntemi/ham çıktı eklenmeli |
| Payload şifreli | Kanıtlanmadı |
| Şifreleme algoritması/modu | Bilinmiyor |
| Payload'da işlemci kodu / RF tabloları | Olası, henüz doğrulanmadı |
| IQ veya analog video komut tablosu | Kanıt yok |

**Öncelikli sonraki adım:** Beş imajın header alanlarını, dosya boyutlarını ve SHA-256 değerlerini tek bir karşılaştırma tablosunda toplamak; ardından payload entropisini blok bazında yeniden ölçmek. Bu sonuçlar gelmeden “şifreli” veya “AES” sonucuna varılmamalı.
