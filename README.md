# Bluetooth qurilmalar auditi

Linux va BlueZ uchun yengil, Python standart kutubxonasiga asoslangan yordamchi dastur. Kompyuterda juftlangan Bluetooth qurilmalarini ko‘rsatib, `bluetoothctl` taqdim etadigan tanlangan metama’lumotlarni chiqaradi.

**Maxfiylik chegarasi:** dastur Bluetooth radio trafikni tinglamaydi, klaviatura tugmalarini yoki kiritilgan matnni o‘qimaydi, hech qanday qurilmaga ulanmaydi va ma’lumotni tarmoqqa yubormaydi. U faqat mahalliy `bluetoothctl` buyruqlarini chaажруулна.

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

## Cheklovlar

Ko‘rsatilgan metama’lumotlar qurilmaning firmware’i xavfsizligini yoki aloqa shifrlanishini isbotlamaydi. Xavfsizlik bo‘yicha xulosa chiqarish uchun ishlab chiqaruvchi hujjatlari, firmware versiyasi va alohida, ruxsatli test muhiti kerak.
