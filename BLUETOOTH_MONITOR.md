# Bluetooth metadata monitor

Bluetooth qurilmalarining efir metama’lumotlarini kuzatuvchi loyiha. Windows GUI **Bluetooth LE reklama signallaridan** quyidagilarni chiqaradi: ko‘rinadigan identifikator, nom, HID belgisi, RSSI, RSSI mediana, taxminiy masofa, oxirgi ko‘rilgan vaqt va kuzatuv soni.

## Windows’da ishga tushirish

1. Windows 10/11 kompyuterida ichki Bluetooth adapter yoqilgan bo‘lsin. Wi-Fi adapteri o‘zi Bluetooth skaner vazifasini bajarmaydi.
2. Python 3.9+ o‘rnating va repozitoriyani yuklab oling.
3. Repozitoriya papkasida PowerShell ochib bajaring:

```powershell
python -m pip install -r requirements.txt
python windows_bluetooth_gui.py
```

Ilova oynasida **Skanerlashni boshlash** tugmasini bosing. To‘xtatish uchun **To‘xtatish** tugmasi mavjud. **CSV ga saqlash** tugmasi joriy natijalarni faylga yozadi.

Windows va adapter cheklovlariga ko‘ra BLE reklama qurilmalarigina ko‘rinishi mumkin; Classic Bluetooth qurilmalarining efir metama’lumotlari ko‘rinmasligi mumkin. Ba’zi OS/API versiyalari BLE manzilini yashirishi yoki qurilma random manzil ishlatishi mumkin, shuning uchun MAC/manzil ma’lumoti doimiy yoki kafolatlangan emas. BLE reklama paketi ko‘rinishi qurilma ulanganini, ma’lumot uzatayotganini yoki klaviatura ekanini tasdiqlamaydi.

## HID belgisi

`HID` ustuni reklama paketida standart HID xizmati (UUID `0x1812`) e’lon qilinganini ko‘rsatadi. Bu klaviatura yoki sichqoncha ekanini faqat taxminan bildiradi. Klaviatura va sichqonchani farqlash, shuningdek, reklama paketi bu xizmatni e’lon qilmaydigan qurilmalarni aniqlash uchun alohida sinov kerak.

## Masofa

Masofa log-distance path-loss modeli bilan hisoblanadi: `d = 10^((RSSI_1m − mediana) / (10·n))`. Standart qiymatlar `DEFAULT_RSSI_AT_1M = -59 dBm` va `DEFAULT_PATH_LOSS_N = 2.5` `ble_metadata.py` faylida. Ular xonangizda kalibrlanishi kerak. Masofa taxminiy: devor, odam tanasi va ko‘p yo‘lli aks etish xatoni katta qiladi. Mediana oxirgi 10 ta o‘lchovdan olinadi, shuning uchun bitta keskin sakrash natijani buzmaydi.

## Maxfiylik

- Ekranda va CSV da qurilma identifikatori standart holatda **sessiyaga xos xesh** bo‘ladi. Xesh tasodifiy tuzga (salt) bog‘liq, shuning uchun sessiyalar orasida bir xil qurilmani bog‘lab bo‘lmaydi.
- **Haqiqiy manzilni ko‘rsatish** katakchasi faqat sessiya ichida, qo‘lda yoqilganda haqiqiy manzilni ko‘rsatadi. CSV ham shu katakchaga bog‘liq.
- Qurilma **nomlari CSV ga yozilmaydi**. Ekranda ular faqat sessiya davomida ko‘rinadi.
- Dastur tugma bosishlarini, GATT xizmatlarini yoki paket mazmunini o‘qimaydi, qurilmalarga ulanmaydi.

Uni ruxsatli va qonuniy test muhitida ishlating. Tadqiqotda ma’lumotni saqlash, anonimlashtirish va o‘chirish muddati etika protokolida belgilangan bo‘lishi kerak.

## Demo

```bash
python bluetooth_metadata_monitor.py --demo
```

Demo faqat sintetik namunani ko‘rsatadi; u haqiqiy Bluetooth skaneri emas. Ekranda `DEMO` belgisi chiqadi. `--demo`siz ishga tushirilsa, terminal monitor xato berib to‘xtaydi: jonli skanerlash uchun `windows_bluetooth_gui.py` ishlatiladi.

## Testlar

```powershell
python -m unittest discover -s tests -v
```

## Boshqa skript

`bluetooth_audit.py` BlueZ `bluetoothctl` yordamida mahalliy kompyuterga juftlangan qurilmalarni ko‘rsatadi. U efir skaneri emas.
