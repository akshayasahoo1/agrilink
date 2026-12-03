# 🌾 AgriLink – Strengthening Market Linkages & Price Discovery for Farmers

**Course:** INT253 – Web Development in Python using Django
**Student:** Akshaya Kumar Sahoo  **Reg. No.:** 12321958

AgriLink is a Django web application that helps farmers discover fair crop prices, compare mandis (wholesale markets) and sell directly to buyers. It combines a live price dashboard, trend charts, a farmer–buyer marketplace with offers, price alerts and a profit calculator.

---

## 1. Features (modules)

| # | Module | What it does |
|---|--------|--------------|
| 1 | Accounts | Farmer / buyer registration, login, logout, profile, role-based access |
| 2 | Crop prices | Average price, 7-day change, best mandi and MSP comparison for 12 crops |
| 3 | Crop detail | 7/30/90-day trend chart (Chart.js), mandi comparison, 7-day outlook, MSP advice |
| 4 | Mandi rates | Latest min / modal / max price per mandi with filters; users can report prices (unverified until staff review) |
| 5 | Marketplace | Farmers list produce; each ask price is compared with the live market average |
| 6 | Offers & deals | Buyers bid, farmers accept / decline, quantity updates, phone shared only after acceptance |
| 7 | Price alerts | Above / below targets; notifications are created automatically when new prices arrive |
| 8 | Profit calculator | Net take-home per mandi after transport, commission and cultivation cost |
| 9 | Notifications & dashboards | Role-specific dashboards and an in-app notification centre |
| 10 | Admin panel | Manage crops, mandis, prices, listings, offers and users at `/admin/` |

## 2. Technology stack

- **Backend:** Python 3.10+, Django 5.x (MTV pattern, Django ORM)
- **Database:** SQLite locally, PostgreSQL (Neon / Supabase / Vercel Postgres) in production
- **Frontend:** Django templates, custom CSS, vanilla JavaScript, Chart.js 4 (CDN), Google Fonts
- **Static files:** WhiteNoise
- **Deployment:** Vercel (serverless) + external PostgreSQL

## 3. Project structure

```
agrilink/
├── manage.py                     Django command-line entry point
├── requirements.txt              Python dependencies
├── README.md                     This file
├── .env.example                  Environment variables needed in production
├── .gitignore
├── config/                       Project configuration
│   ├── settings.py               Settings (reads DATABASE_URL, SECRET_KEY, DEBUG from environment)
│   ├── urls.py                   Root URLs (admin + core app)
│   ├── wsgi.py                   WSGI entry point; exposes `app` for Vercel
│   └── asgi.py
├── core/                         Main application
│   ├── models.py                 Profile, Commodity, Market, PriceEntry, Listing, Offer, Alert, Notification
│   ├── views.py                  All page logic, price statistics, forecast and calculator
│   ├── forms.py                  Styled forms (register, listing, offer, price report, alert, profile)
│   ├── urls.py                   App URL routes
│   ├── admin.py                  Django admin configuration
│   ├── context.py                Context processor (unread notification count)
│   ├── migrations/               Database migrations
│   └── management/commands/
│       └── seed_data.py          Loads demo crops, mandis, 45 days of prices, users and listings
├── templates/                    HTML templates
│   ├── base.html                 Layout: navbar, messages, footer
│   ├── home.html  prices.html  commodity.html  rates.html  calculator.html
│   ├── listings.html  listing_detail.html  offers.html
│   ├── alerts.html  notifications.html  dashboard.html
│   ├── form.html                 Generic form page (login, register, listing, report, profile)
│   └── _change.html              Price-change badge partial
├── static/
│   ├── css/style.css             Design system and responsive layout
│   └── js/app.js                 Mobile menu, message auto-dismiss, confirm dialogs
└── staticfiles/                  Collected static files folder (kept empty in Git)
```

## 4. Data model

| Model | Key fields | Relationships |
|-------|-----------|---------------|
| Profile | role (farmer/buyer), phone, state, district | One-to-one with User |
| Commodity | name, category, emoji, MSP | Has many PriceEntry, Listing, Alert |
| Market | name, state, district | Has many PriceEntry |
| PriceEntry | date, min, modal, max, verified | Unique per crop + mandi + date |
| Listing | quantity, ask price, grade, location, status | Belongs to farmer and crop |
| Offer | price, quantity, message, status | Belongs to listing and buyer |
| Alert | condition (above/below), target price, active | Belongs to user and crop |
| Notification | message, link, read | Belongs to user |

## 5. URL map

| URL | Page | Access |
|-----|------|--------|
| `/` | Home | Public |
| `/register/`, `/login/`, `/logout/` | Authentication | Public |
| `/prices/`, `/prices/<id>/` | Crop prices, crop detail | Public |
| `/api/series/<id>/?days=30` | JSON price series for charts | Public |
| `/rates/`, `/rates/report/` | Mandi rates, report a price | Public / logged in |
| `/calculator/` | Profit calculator | Public |
| `/market/`, `/market/<id>/` | Marketplace, listing detail | Public |
| `/market/new/`, `/market/<id>/edit/` | Create / edit listing | Farmers |
| `/offers/` | Offers and deals | Logged in |
| `/alerts/`, `/notifications/`, `/dashboard/`, `/profile/` | User pages | Logged in |
| `/admin/` | Admin site | Staff |

## 6. Run locally

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data      # demo data
python manage.py runserver
```
Open http://127.0.0.1:8000. With no `DATABASE_URL` set, the project uses a local SQLite file.

### Demo logins

| Role | Username | Password |
|------|----------|----------|
| Farmer | farmer1 | farmer123 |
| Farmer | farmer2 | farmer123 |
| Buyer | buyer1 | buyer123 |
| Admin (`/admin/`) | admin | admin123 |

## 7. Deploy on GitHub + Vercel

> **Why a separate database?** Vercel runs Django as a serverless function with a **read-only filesystem**. SQLite then fails on login and signup with `OperationalError: attempt to write a readonly database`. Production therefore needs an external PostgreSQL database.

1. **Create a free PostgreSQL database** (for example at neon.tech) and copy its connection string.
2. **Set environment variables** in Vercel → Project → Settings → Environment Variables:

   | Name | Value |
   |------|-------|
   | `DATABASE_URL` | Your PostgreSQL connection string (ends with `?sslmode=require`) |
   | `SECRET_KEY` | A long random string |
   | `DEBUG` | `False` |

3. **Create tables and demo data once from your computer**, pointing at the same database:
   ```bash
   # Windows PowerShell
   $env:DATABASE_URL="postgresql://USER:PASSWORD@HOST/DB?sslmode=require"
   # Linux / macOS:  export DATABASE_URL="postgresql://..."
   python manage.py migrate
   python manage.py seed_data
   python manage.py createsuperuser     # optional own admin
   ```
4. **Push to GitHub** (do not commit `db.sqlite3` or `.env`):
   ```bash
   git add .
   git commit -m "Use PostgreSQL on Vercel"
   git push
   ```
5. **Redeploy** on Vercel (it redeploys on every push). Registration and login now save to PostgreSQL.

### Troubleshooting

| Problem | Fix |
|---------|-----|
| `attempt to write a readonly database` | `DATABASE_URL` is missing in Vercel, or the project was not redeployed |
| `relation "auth_user" does not exist` | Run `python manage.py migrate` against the production `DATABASE_URL` (step 3) |
| `CSRF verification failed` | Add your custom domain to the `CSRF_TRUSTED_ORIGINS` environment variable (`.vercel.app` is already allowed) |
| `DisallowedHost` | Add your custom domain to the `ALLOWED_HOSTS` environment variable |
| Styles missing | Make sure `whitenoise` is in `requirements.txt` and `static/` is committed |

## 8. Security notes

Passwords are hashed by Django, all state-changing actions use POST with CSRF tokens, pages are role-restricted, and phone numbers are revealed only after an offer is accepted. Change the demo passwords and use a strong `SECRET_KEY` in production.

## 9. Limitations and future scope

Price data is demo data; the 7-day outlook is a simple linear trend; distances in the calculator are estimates. Future work: live government price feeds, SMS alerts, multilingual support, online payments and logistics, machine-learning price forecasts.

