import certifi
from datetime import datetime, timedelta
from decimal import Decimal
import os
from urllib.parse import urlparse

import pymysql
from dotenv import load_dotenv

load_dotenv()


def ensure_database_exists():
    """Create the target MySQL database if it does not already exist."""
    db_url = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:auction1234@127.0.0.1:3306/auction_db",
    )
    parsed = urlparse(db_url.replace("mysql+pymysql://", "mysql://"))
    db_name = parsed.path.lstrip("/")
    if not db_name:
        return
    conn = pymysql.connect(
        host=parsed.hostname or "127.0.0.1",
        port=parsed.port or 3306,
        user=parsed.username or "root",
        password=parsed.password or "",
        ssl={"ca": certifi.where()},
        connect_timeout=10,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()


def seed_data():
    """Populate initial admin, sample users, sample auctions, and sample bids."""
    ensure_database_exists()

    from app import create_app
    from app.extensions import db
    from app.models import User, Auction, Bid

    app = create_app()
    with app.app_context():
        db.create_all()

        if User.query.first() is not None:
            print("Database already seeded. Skipping duplicate seed.")
            return

        now = datetime.now()

        admin = User(
            name="System Admin",
            email="admin@auctionhub.local",
            phone="9999999999",
            username="admin",
            role="admin",
            account_status="active",
        )
        admin.set_password("Admin@123")

        alice = User(
            name="Alice Sharma",
            email="alice@example.com",
            phone="9876543210",
            username="alice",
            role="user",
            account_status="active",
        )
        alice.set_password("User@1234")

        bob = User(
            name="Bob Verma",
            email="bob@example.com",
            phone="9876543211",
            username="bob",
            role="user",
            account_status="active",
        )
        bob.set_password("User@1234")

        charlie = User(
            name="Charlie Patel",
            email="charlie@example.com",
            phone="9876543212",
            username="charlie",
            role="user",
            account_status="active",
        )
        charlie.set_password("User@1234")

        db.session.add_all([admin, alice, bob, charlie])
        db.session.flush()

        # 8 approved/ended sample auctions across all categories + 1 pending auction
        auctions_spec = [
            {
                "seller": alice,
                "item_name": "Sony WH-1000XM5 Wireless Headphones",
                "description": "Barely used noise-cancelling over-ear headphones with original carrying case and USB-C cable.",
                "category": "Electronics",
                "starting_price": Decimal("12000.00"),
                "duration_hours": 48,
                "start_offset_hours": -6,
                "status": "approved",
                "bids": [
                    (bob, Decimal("12500.00"), -4),
                    (charlie, Decimal("13200.00"), -2),
                ],
            },
            {
                "seller": bob,
                "item_name": "Apple iPad Air (5th Gen, 64GB)",
                "description": "Mint condition Space Gray iPad Air with M1 chip and magnetic folio cover.",
                "category": "Electronics",
                "starting_price": Decimal("28000.00"),
                "duration_hours": 72,
                "start_offset_hours": -12,
                "status": "approved",
                "bids": [
                    (alice, Decimal("29000.00"), -5),
                ],
            },
            {
                "seller": charlie,
                "item_name": "Clean Code & Designing Data-Intensive Applications Bundle",
                "description": "Hardcover collector editions in pristine condition, no highlights or dog-ears.",
                "category": "Books",
                "starting_price": Decimal("1500.00"),
                "duration_hours": 36,
                "start_offset_hours": -4,
                "status": "approved",
                "bids": [
                    (alice, Decimal("1700.00"), -1),
                ],
            },
            {
                "seller": alice,
                "item_name": "Hand-Painted Himalayan Landscape Canvas",
                "description": "Original 24x36 inch oil on stretched canvas signed by the artist.",
                "category": "Art",
                "starting_price": Decimal("4500.00"),
                "duration_hours": 96,
                "start_offset_hours": -10,
                "status": "approved",
                "bids": [],
            },
            {
                "seller": bob,
                "item_name": "Vintage Leather Messenger Bag",
                "description": "Full-grain tan leather messenger bag with brass buckles, fits up to 15-inch laptops.",
                "category": "Fashion",
                "starting_price": Decimal("2200.00"),
                "duration_hours": 24,
                "start_offset_hours": -3,
                "status": "approved",
                "bids": [
                    (charlie, Decimal("2500.00"), -1),
                ],
            },
            {
                "seller": charlie,
                "item_name": "De'Longhi Espresso & Cappuccino Maker",
                "description": "Stainless steel 15-bar pump espresso machine with milk frother wand.",
                "category": "Home",
                "starting_price": Decimal("8000.00"),
                "duration_hours": 60,
                "start_offset_hours": -8,
                "status": "approved",
                "bids": [],
            },
            {
                "seller": alice,
                "item_name": "Collectible Mechanical Chess Clock",
                "description": "Classic wooden analog tournament chess clock in working condition.",
                "category": "Other",
                "starting_price": Decimal("1800.00"),
                "duration_hours": 30,
                "start_offset_hours": -2,
                "status": "approved",
                "bids": [
                    (bob, Decimal("2000.00"), -1),
                ],
            },
            {
                "seller": bob,
                "item_name": "Kindle Paperwhite (11th Gen, 16GB)",
                "description": "Waterproof 6.8-inch glare-free display e-reader with adjustable warm light.",
                "category": "Electronics",
                "starting_price": Decimal("6500.00"),
                "duration_hours": 24,
                "start_offset_hours": -30,
                "status": "ended",
                "bids": [
                    (alice, Decimal("7000.00"), -20),
                    (charlie, Decimal("7600.00"), -10),
                ],
            },
            {
                "seller": alice,
                "item_name": "Fossil Minimalist Chronograph Watch",
                "description": "Stainless steel 42mm dial watch with dark brown leather strap in box.",
                "category": "Fashion",
                "starting_price": Decimal("3800.00"),
                "duration_hours": 40,
                "start_offset_hours": -5,
                "status": "approved",
                "bids": [],
            },
            {
                "seller": bob,
                "item_name": "Philips Air Purifier Series 1000",
                "description": "HEPA filter air purifier for bedrooms up to 300 sq ft, whisper-quiet sleep mode.",
                "category": "Home",
                "starting_price": Decimal("5200.00"),
                "duration_hours": 50,
                "start_offset_hours": -7,
                "status": "approved",
                "bids": [
                    (alice, Decimal("5400.00"), -2),
                ],
            },
            {
                "seller": charlie,
                "item_name": "Atomic Habits & The Pragmatic Programmer Set",
                "description": "Paperback + anniversary edition hardcover combo in brand-new unread condition.",
                "category": "Books",
                "starting_price": Decimal("900.00"),
                "duration_hours": 18,
                "start_offset_hours": -1,
                "status": "approved",
                "bids": [],
            },
            {
                "seller": charlie,
                "item_name": "Mechanical Keyboard Keychron K2 Pro",
                "description": "Hot-swappable wireless mechanical keyboard with brown tactile switches.",
                "category": "Electronics",
                "starting_price": Decimal("5500.00"),
                "duration_hours": 48,
                "start_offset_hours": 0,
                "status": "pending",
                "bids": [],
            },
        ]

        for spec in auctions_spec:
            if spec["status"] == "pending":
                start_time = None
                end_time = None
            else:
                start_time = now + timedelta(hours=spec["start_offset_hours"])
                end_time = start_time + timedelta(hours=spec["duration_hours"])

            auction = Auction(
                seller_id=spec["seller"].user_id,
                item_name=spec["item_name"],
                description=spec["description"],
                category=spec["category"],
                starting_price=spec["starting_price"],
                current_highest_bid=spec["starting_price"],
                highest_bidder_id=None,
                duration_hours=spec["duration_hours"],
                start_time=start_time,
                end_time=end_time,
                auction_status=spec["status"],
            )
            db.session.add(auction)
            db.session.flush()

            for bidder, amount, bid_offset_hours in spec["bids"]:
                bid = Bid(
                    auction_id=auction.auction_id,
                    user_id=bidder.user_id,
                    bid_amount=amount,
                    bid_time=now + timedelta(hours=bid_offset_hours),
                )
                db.session.add(bid)
                auction.current_highest_bid = amount
                auction.highest_bidder_id = bidder.user_id

        db.session.commit()
        print(
            f"Seeded {User.query.count()} users, {Auction.query.count()} auctions, "
            f"and {Bid.query.count()} bids."
        )


if __name__ == "__main__":
    seed_data()
