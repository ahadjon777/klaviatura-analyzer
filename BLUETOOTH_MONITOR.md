# Bluetooth metadata monitor

Bluetooth qurilmalarining efir metama’lumotlarini kuzatuvchi loyiha. Boshlang‘ich versiya **nom, MAC, RSSI, oxirgi ko‘rilgan vaqt va kuzatuv soni**ni ko‘rsatadi.

## Xavfsizlik chegarasi

Bu dastur:

- tugma bosishlarini yoki kiritilgan matnni yozib olmaydi;
- shifrlangan Bluetooth trafikni ochmaydi;
- radio paket ichidagi foydalanuvchi foydali yukini o‘qimaydi;
- faqat o‘zingizning ruxsatli laboratoriya muhitida ishlatilishi kerak.

## Demo

To‘liq platforma skaneri qo‘shilmaguncha namoyish ma’lumotlari bilan ishlatish mumkin:

```bash
python bluetooth_metadata_monitor.py --demo
```

## Keyingi bosqichlar

1. Windows yoki Linux uchun BLE/BlueZ adapterini ulash.
2. MAC randomization va RSSI kuzatuvini aniqlash.
3. Reklama paketi va ulangan qurilmalar uchun alohida o‘lchovlarni saqlash.
4. Faqat ruxsatli test qurilmalarida avtomatlashtirilgan tahlil.

## Talablar

- Python 3.9+

## Litsenziya

Loyiha MIT litsenziyasi ostida.
