from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import wraps
import re

from flask import abort
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Auction, CATEGORIES

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^\d{10}$")
USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_]{4,20}$")


def admin_required(view_func):
    """Restrict access to authenticated users with the 'admin' role."""

    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped


def refresh_auction_status(auction, commit=True):
    """Transition an approved auction to 'ended' once its end_time passes."""
    if (
        auction is not None
        and auction.auction_status == "approved"
        and auction.end_time is not None
        and datetime.now() >= auction.end_time
    ):
        auction.auction_status = "ended"
        if commit:
            db.session.commit()
    return auction


def refresh_expired_auctions():
    """Bulk-refresh any approved auctions whose end_time has passed."""
    now = datetime.now()
    expired = (
        Auction.query.filter_by(auction_status="approved")
        .filter(Auction.end_time <= now)
        .all()
    )
    if expired:
        for item in expired:
            item.auction_status = "ended"
        db.session.commit()


def validate_registration(name, email, phone, username, password, confirm_password):
    """Validate user registration fields and return a list of error messages."""
    errors = []
    if not all([name, email, phone, username, password, confirm_password]):
        errors.append("All fields are required.")
        return errors

    if len(name) < 2 or len(name) > 100:
        errors.append("Full name must be between 2 and 100 characters.")
    if not EMAIL_REGEX.match(email):
        errors.append("Please enter a valid email address.")
    if not PHONE_REGEX.match(phone):
        errors.append("Phone number must be exactly 10 digits.")
    if not USERNAME_REGEX.match(username):
        errors.append(
            "Username must be 4-20 characters (letters, numbers, underscores only)."
        )
    if (
        len(password) < 8
        or not any(ch.isalpha() for ch in password)
        or not any(ch.isdigit() for ch in password)
    ):
        errors.append(
            "Password must be at least 8 characters and include at least one letter and one number."
        )
    if password != confirm_password:
        errors.append("Passwords do not match.")
    return errors


def validate_auction_input(item_name, description, category, starting_price_raw, duration_raw):
    """Validate create-auction form inputs and return (cleaned_data, errors)."""
    errors = []
    if not all([item_name, description, category, starting_price_raw, duration_raw]):
        errors.append("All auction fields are required.")
        return None, errors

    if len(item_name) < 3 or len(item_name) > 150:
        errors.append("Item name must be between 3 and 150 characters.")
    if len(description) < 10:
        errors.append("Description must be at least 10 characters long.")
    if category not in CATEGORIES:
        errors.append("Please choose a valid category.")

    starting_price = None
    try:
        starting_price = Decimal(starting_price_raw)
        if starting_price <= Decimal("0"):
            errors.append("Starting price must be greater than ₹0.")
        elif starting_price > Decimal("99999999.99"):
            errors.append("Starting price exceeds the maximum allowed amount.")
        elif starting_price.as_tuple().exponent < -2:
            errors.append("Starting price can have at most 2 decimal places.")
    except (InvalidOperation, ValueError, TypeError):
        errors.append("Starting price must be a valid number.")

    duration_hours = None
    try:
        duration_hours = int(duration_raw)
        if duration_hours < 1 or duration_hours > 168:
            errors.append("Duration must be between 1 and 168 hours.")
    except (ValueError, TypeError):
        errors.append("Duration must be a whole number of hours.")

    if errors:
        return None, errors

    return {
        "item_name": item_name,
        "description": description,
        "category": category,
        "starting_price": starting_price.quantize(Decimal("0.01")),
        "duration_hours": duration_hours,
    }, []


def validate_bid(auction, user, bid_amount_raw):
    """Validate a bid against auction state, ownership, and minimum increment rules."""
    if not user or not user.is_authenticated:
        return None, "You must be logged in to place a bid."
    if user.account_status != "active":
        return None, "Your account is inactive and cannot place bids."
    if auction is None:
        return None, "Auction not found."

    refresh_auction_status(auction, commit=False)

    if auction.auction_status != "approved":
        return None, "This auction is not currently open for bidding."
    if auction.end_time is not None and datetime.now() >= auction.end_time:
        auction.auction_status = "ended"
        return None, "This auction has already ended."
    if auction.seller_id == user.user_id:
        return None, "Sellers cannot bid on their own auction."

    try:
        bid_amount = Decimal(str(bid_amount_raw).strip())
    except (InvalidOperation, ValueError, TypeError):
        return None, "Please enter a valid numeric bid amount."

    if bid_amount.is_nan() or bid_amount.is_infinite():
        return None, "Please enter a valid numeric bid amount."
    if bid_amount.as_tuple().exponent < -2:
        return None, "Bid amount can have at most 2 decimal places."

    current_high = Decimal(auction.current_highest_bid)
    min_required = current_high + Decimal("1.00")
    if bid_amount <= current_high:
        return (
            None,
            f"Bid must be strictly higher than the current highest bid (₹{current_high:.2f}).",
        )
    if bid_amount < min_required:
        return (
            None,
            f"Minimum bid increment is ₹1. Please bid at least ₹{min_required:.2f}.",
        )
    if bid_amount > Decimal("99999999.99"):
        return None, "Bid amount exceeds the maximum allowed limit."

    return bid_amount.quantize(Decimal("0.01")), None
