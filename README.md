# AuctionHub — Online Auction System

A full-stack Online Auction System built with Python, Flask, Flask-SQLAlchemy, Flask-Login, MySQL 8, Bootstrap 5, and vanilla JavaScript.

## Features

- **User Authentication:** Registration with client & server validation, login by username or email, Werkzeug password hashing, role-based navigation, and logout.
- **Browse & Search:** Paginated live auction cards (9 per page), keyword search across item names and descriptions, category filter, and live JavaScript countdown timers.
- **Bidding:** Row-locked transactional bidding (`SELECT ... FOR UPDATE`), minimum ₹1 increment validation, seller self-bid protection, and a **My Bids** page with Winning/Outbid badges.
- **Create Auctions:** Users can submit auctions for admin review and track pending/approved/rejected/ended status in **My Listings**.
- **Admin Panel:** Dashboard metrics, pending auction review (Approve/Reject with timestamps), and user management (search, view details, activate/deactivate accounts).
- **Auction Results:** Final result page displaying winner, winning amount, or no-bid status once an auction ends.
- **Security:** CSRF protection on all POST forms (`Flask-WTF`), parameterized ORM queries, Jinja2 auto-escaping, `@admin_required` access control, and inactive-user session rejection.

## Project Structure

```
auction_system/
├── app/
│   ├── __init__.py          # Application factory, blueprints, error handlers
│   ├── config.py            # Environment configuration (.env)
│   ├── extensions.py        # SQLAlchemy, LoginManager, CSRFProtect
│   ├── models.py            # User, Auction, Bid ORM models
│   ├── utils.py             # Decorators, validators, auction status helpers
│   ├── auth/routes.py       # Register, login, logout
│   ├── auctions/routes.py   # Browse, search, detail, bid, my-bids, create, result
│   ├── admin/routes.py      # Dashboard, auction review, user management
│   ├── templates/           # Jinja2 HTML5 + Bootstrap 5 templates
│   └── static/              # CSS3 and vanilla JavaScript
├── seed.py                  # Database creation & sample data seeder
├── run.py                   # Flask development entry point
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variable template
└── .gitignore
```

## Setup & Installation

### 1. Create MySQL Database

Ensure MySQL 8 is running, then create the database (note: `seed.py` also creates `auction_db` automatically if it does not exist):

```sql
CREATE DATABASE IF NOT EXISTS auction_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and update your secret key and MySQL credentials:

```env
SECRET_KEY=your-secure-random-secret-key
DATABASE_URL=mysql+pymysql://root:auction1234@127.0.0.1:3306/auction_db
```

### 3. Create Virtual Environment & Install Requirements

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Seed the Database

```powershell
python seed.py
```

### 5. Run the Application

```powershell
python run.py
```

Open `http://127.0.0.1:5000` in your browser.

## Demo Credentials

| Role | Username | Email | Password |
|---|---|---|---|
| Admin | `admin` | `admin@auctionhub.local` | `Admin@123` |
| User | `alice` | `alice@example.com` | `User@1234` |
| User | `bob` | `bob@example.com` | `User@1234` |
| User | `charlie` | `charlie@example.com` | `User@1234` |
