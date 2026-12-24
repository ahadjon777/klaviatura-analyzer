# Bluetooth qurilmalar auditi

Linux va BlueZ uchun yengil, Python standart kutubxonasiga asoslangan yordamchi dastur. Kompyuterda juftlangan Bluetooth qurilmalarini ko‘rsatib, `bluetoothctl` taqdim etadigan tanlangan metama’lumotlarni chiqaradi.

**Maxfiylik chegarasi:** dastur Bluetooth radio trafikni tinglamaydi, klaviatura tugmalarini yoki kiritilgan matnni o‘qimaydi, hech qanday qurilmaga ulanmaydi va ma’lumotni tarmoqqa yubormaydi. U faqat mahalliy `bluetoothctl` buyruqlarini chaqiradi.

## Talablar

- Linux
- Python 3.9 yoki yangiroq
- BlueZ (`bluetoothctl` buyrug‘i)

Ubuntu/Debian’da BlueZ o‘rnatish:

```bash
sudo apt install bluez
```

## Ishga tushirish

```bash
python3 bluetooth_audit.py
```

Dastur juftlangan qurilma nomi, Bluetooth manzili va mavjud bo‘lsa `Paired`, `Bonded`, `Trusted`, `Blocked`, `Connected` hamda UUID maydonlarini chiqaradi. Bluetooth xizmatiga kirish huquqi yoki adapter holati natijaga ta’sir qilishi mumkin.

## Tekshiruvlar

```bash
python3 -m unittest discover -s tests -v
```

## Windows BLE dashboard

`windows_bluetooth_gui.py` instrument-uslubidagi grafik interfeysni ochadi. **Demo spektr** faqat sintetik ko‘rgazmali signal chizadi; haqiqiy adapterdan olingan o‘lchov emas. **BLE skanerlashni boshlash** rejimi esa Windows/OS taqdim etgan BLE reklama metama’lumotlari va RSSI vaqt qatorinigina ko‘rsatadi. **Security Panel** pairing/shifrlashni faqat mavjud metadata chegarasida izohlaydi: ulanish qilinmagani uchun shifrlash holati noma’lum, deshifrlash va tugma yozib olish yo‘q. OS API kanal o‘lchovlarini bermagani uchun live grafik 2.4 GHz RF spektri emas.

Windows 10/11 va Python 3.9+ tizimida:

```powershell
python -m pip install -r requirements.txt
python windows_bluetooth_gui.py
```

Ilova qurilmalarga ulanmaydi, GATT xizmatlarini yoki reklama payload mazmunini o‘qimaydi, klaviatura tugmalarini qayd etmaydi. Batafsil ma’lumot `BLUETOOTH_MONITOR.md` faylida.

## Cheklovlar

Ko‘rsatilgan metama’lumotlar qurilmaning firmware’i xavfsizligini yoki aloqa shifrlanishini isbotlamaydi. Xavfsizlik bo‘yicha xulosa chiqarish uchun ishlab chiqaruvchi hujjatlari, firmware versiyasi va alohida, ruxsatli test muhiti kerak.
