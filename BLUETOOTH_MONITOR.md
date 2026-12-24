# Bluetooth metadata monitor

Bluetooth qurilmalarining efir metama’lumotlarini kuzatuvchi loyiha. Boshlang‘ich Windows GUI **Bluetooth LE reklama signallaridan** nom, ko‘rinadigan manzil (adapter/API taqdim etsa), RSSI, oxirgi ko‘rilgan vaqt va kuzatuv sonini chiqaradi.

## Windows’da ishga tushirish

1. Windows 10/11 kompyuterida ichki Bluetooth adapter yoqilgan bo‘lsin. Wi-Fi adapteri o‘zi Bluetooth skaner vazifasini bajarmaydi.
2. Python 3.9+ o‘rnating va repozitoriyani yuklab oling.
3. Repozitoriya papkasida PowerShell ochib bajaring:

```powershell
python -m pip install -r requirements.txt
python windows_bluetooth_gui.py
```

Ilova instrument-uslubidagi spektr dashboardini ochadi. **Demo spektr** sintetik namuna chizadi va radio adapterdan o‘qimaydi. **BLE skanerlashni boshlash** tugmasi jonli rejimga o‘tkazib, OS bergan RSSI qiymatlarining vaqt qatorini va qurilmalar ro‘yxatini ko‘rsatadi. **Security Panel** pairing/shifrlash holati haqida cheklovlarni ko‘rsatadi: pairing qilinmaydi, shu sabab shifrlash holatini aniqlab bo‘lmaydi; deshifrlash va klaviatura kiritmalarini yozib olish yo‘q. To‘xtatish uchun **To‘xtatish** tugmasi mavjud. Jonli rejimdagi RSSI grafiki RF spektri emas: standart OS skan API odatda kanal o‘lchovlarini taqdim etmaydi.

Windows va adapter cheklovlariga ko‘ra BLE reklama qurilmalarigina ko‘rinishi mumkin; Classic Bluetooth qurilmalarining efir metama’lumotlari ko‘rinmasligi mumkin. Ba’zi OS/API versiyalari BLE manzilini yashirishi yoki qurilma random manzil ishlatishi mumkin, shuning uchun MAC/manzil ma’lumoti doimiy yoki kafolatlangan emas. BLE reklama paketi ko‘rinishi qurilma ulanganini, ma’lumot uzatayotganini yoki klaviatura ekanini tasdiqlamaydi.

## Demo

```bash
python bluetooth_metadata_monitor.py --demo
```

Demo faqat sintetik namunani ko‘rsatadi; u haqiqiy Bluetooth skaneri emas.

## Xavfsizlik va maxfiylik

Dastur faqat operatsion tizim taqdim etgan BLE reklama metama’lumotlarini kuzatadi. U qurilmalarga ulanmaydi, GATT xizmatlarini o‘qimaydi, tugma bosishlarini yoki trafik mazmunini yig‘maydi. Uni ruxsatli va qonuniy test muhitida ishlating.

## Boshqa skript

`bluetooth_audit.py` BlueZ `bluetoothctl` yordamida mahalliy kompyuterga juftlangan qurilmalarni ko‘rsatadi. U efir skaneri emas.
