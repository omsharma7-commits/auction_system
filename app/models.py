from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


CATEGORIES = ("Electronics", "Books", "Art", "Fashion", "Home", "Other")


class User(UserMixin, db.Model):
    """Registered user or administrator account (D1 - User Data Store)."""

    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    phone = db.Column(db.String(15), nullable=False)
    username = db.Column(db.String(50), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.Enum("user", "admin", name="user_role"),
        nullable=False,
        default="user",
    )
    account_status = db.Column(
        db.Enum("active", "inactive", name="account_status"),
        nullable=False,
        default="active",
    )
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    auctions_sold = db.relationship(
        "Auction",
        foreign_keys="Auction.seller_id",
        back_populates="seller",
        lazy=True,
    )
    bids = db.relationship("Bid", back_populates="bidder", lazy=True)

    def get_id(self):
        return str(self.user_id)

    @property
    def is_active(self):
        return self.account_status == "active"

    @property
    def is_admin(self):
        return self.role == "admin"

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Auction(db.Model):
    """Auction listing and live bidding state (D2 - Auction Data Store)."""

    __tablename__ = "auctions"

    auction_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    seller_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id"), nullable=False
    )
    item_name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    starting_price = db.Column(db.Numeric(10, 2), nullable=False)
    current_highest_bid = db.Column(db.Numeric(10, 2), nullable=False)
    highest_bidder_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id"), nullable=True
    )
    duration_hours = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    auction_status = db.Column(
        db.Enum("pending", "approved", "rejected", "ended", name="auction_status"),
        nullable=False,
        default="pending",
    )

    seller = db.relationship(
        "User", foreign_keys=[seller_id], back_populates="auctions_sold"
    )
    highest_bidder = db.relationship("User", foreign_keys=[highest_bidder_id])
    bids = db.relationship(
        "Bid",
        back_populates="auction",
        order_by="Bid.bid_time.desc(), Bid.bid_id.desc()",
        lazy=True,
    )

    def __repr__(self):
        return f"<Auction {self.auction_id}: {self.item_name} ({self.auction_status})>"


class Bid(db.Model):
    """Individual bid placed on an auction (D3 - Bid Data Store)."""

    __tablename__ = "bids"

    bid_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    auction_id = db.Column(
        db.Integer, db.ForeignKey("auctions.auction_id"), nullable=False
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    bid_amount = db.Column(db.Numeric(10, 2), nullable=False)
    bid_time = db.Column(db.DateTime, nullable=False, default=datetime.now)

    auction = db.relationship("Auction", back_populates="bids")
    bidder = db.relationship("User", back_populates="bids")

    def __repr__(self):
        return f"<Bid {self.bid_id}: ₹{self.bid_amount} on auction {self.auction_id}>"
