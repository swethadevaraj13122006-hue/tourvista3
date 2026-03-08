# 🧭 TourVista — Tourism Guide System

## ▶ RUN IN 2 COMMANDS ONLY

```
pip install flask
```
```
cd tourvista
python app.py
```
Open: **http://localhost:5000**

---

## 📁 Structure
```
tourvista/
├── app.py              ← Everything (Flask + DB + API)
├── tourvista.db        ← Auto-created on first run
├── templates/
│   └── index.html      ← Full website
└── static/css/
    └── style.css
```

## ✅ Features
- 15 Destinations (India + World) with INR pricing
- 14 Hotels (3★–5★) with check-in/out times
- 15 Tourist Guides with phone, email, WhatsApp contact
- 8 Trip Packages (all-inclusive, INR)
- Booking system with Passenger details (Name, Passport/Aadhar, Nationality)
- 6 INR Payment methods: UPI, Credit Card, Debit Card, Net Banking, EMI, Cash
- Booking History table with search & filter
- Reviews system + submission form
- 8 Languages: English, हिन्दी, தமிழ், Français, Deutsch, 日本語, العربية, Español
- REST API at /api/...
