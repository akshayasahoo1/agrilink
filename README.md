# AgriLink – Strengthening Market Linkages & Price Discovery for Farmers

A Django web app that helps farmers discover fair prices, compare mandis and sell directly to buyers.

## Run it
```
pip install -r requirements.txt
python manage.py migrate          # (a ready database is already included)
python manage.py seed_data        # optional: reload demo data
python manage.py runserver
```
Open http://127.0.0.1:8000

## Demo logins
| Role   | Username | Password  |
|--------|----------|-----------|
| Farmer | farmer1  | farmer123 |
| Farmer | farmer2  | farmer123 |
| Buyer  | buyer1   | buyer123  |
| Admin  | admin    | admin123  | (at /admin/)

## Modules
1. **Accounts** – farmer / buyer registration, login, profile
2. **Crop prices** – average price, 7-day change, best mandi, MSP comparison
3. **Price detail** – 30/7/90-day trend chart (Chart.js), mandi comparison, 7-day outlook (linear trend), MSP check
4. **Mandi rates** – latest min/modal/max per mandi with filters; users can report prices (unverified until staff review)
5. **Marketplace** – farmers list produce; each ask is compared with the live market average
6. **Offers & deals** – buyers bid, farmers accept/decline, quantity updates, contact details shared on acceptance
7. **Price alerts** – above/below targets create notifications automatically when new prices arrive
8. **Profit calculator** – net take-home per mandi after transport, commission and cultivation cost
9. **Notifications** and role-based **dashboards**
10. **Admin panel** – manage crops, mandis, prices, listings, offers

Change `SECRET_KEY`, set `DEBUG=False` and configure `ALLOWED_HOSTS` before deploying. Prices are demo data.
