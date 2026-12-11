# e-Communion Register

A Django web application built to digitize PCEA Holy Communion attendance verification and dedicated Holy Communion offerings.

## Key Features
* **1-Click Holy Communion Check-In:** Members log attendance on Communion Sunday using a 4-digit service code shared during service, replacing paper communion booklets.
* **District Elder Verification Dashboard:** District Elders verify check-ins for their district with one click and receive automated alerts for members missing over 3 consecutive communions.
* **Dedicated Holy Communion Offering (M-Pesa Daraja):** Integrated Safaricom M-Pesa STK Push and callback handling to track Holy Communion offerings separately from general Sunday offerings.

## Tech Stack
* **Backend:** Python, Django
* **Frontend:** HTML5, CSS3, Bootstrap 5
* **Database:** SQLite
* **Payments:** Safaricom M-Pesa Daraja API (STK Push)

## Local Setup
1. Clone the repository and create a virtual environment:
   `python -m venv .venv`
2. Install dependencies:
   `pip install -r requirements.txt`
3. Create `communion_project/local_settings.py` with your `MPESA_CONSUMER_KEY` and `MPESA_CONSUMER_SECRET`.
4. Run migrations and start the server:
   `python manage.py migrate`
   `python manage.py runserver`
