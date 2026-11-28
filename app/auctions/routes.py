from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models import Auction, Bid, CATEGORIES
from app.utils import (
    refresh_auction_status,
    refresh_expired_auctions,
    validate_auction_input,
    validate_bid,
)

auctions_bp = Blueprint("auctions", __name__)


@auctions_bp.route("/")
@auctions_bp.route("/auctions")
def list_auctions():
    refresh_expired_auctions()
    now = datetime.now()

    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    show = request.args.get("show", "active").strip().lower()
    page = request.args.get("page", 1, type=int)
    if page is None or page < 1:
        page = 1

    if show not in ("active", "ended"):
        show = "active"

    if show == "ended":
        query = Auction.query.filter(Auction.auction_status == "ended")
    else:
        query = Auction.query.filter(
            Auction.auction_status == "approved",
            Auction.end_time > now,
        )

    if category:
        if category not in CATEGORIES:
            flash("Invalid category filter selected.", "warning")
            category = ""
        else:
            query = query.filter(Auction.category == category)

    if q:
        if len(q) > 100:
            flash("Search query is too long (maximum 100 characters).", "warning")
            q = q[:100]
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        query = query.filter(
            or_(
                Auction.item_name.ilike(pattern, escape="\\"),
                Auction.description.ilike(pattern, escape="\\"),
            )
        )

    order_col = Auction.end_time.desc() if show == "ended" else Auction.end_time.asc()
    pagination = query.order_by(order_col).paginate(
        page=page, per_page=9, error_out=False
    )

    return render_template(
        "auctions/list.html",
        page_title="Browse Auctions" if show == "active" else "Ended Auctions",
        auctions=pagination.items,
        pagination=pagination,
        categories=CATEGORIES,
        q=q,
        selected_category=category,
        show=show,
        now=now,
    )


@auctions_bp.route("/auctions/<int:auction_id>")
def auction_detail(auction_id):
    auction = db.session.get(Auction, auction_id)
    if auction is None:
        abort(404)

    refresh_auction_status(auction)

    if auction.auction_status in ("pending", "rejected"):
        is_owner = (
            current_user.is_authenticated and current_user.user_id == auction.seller_id
        )
        is_admin = current_user.is_authenticated and current_user.role == "admin"
        if not (is_owner or is_admin):
            abort(404)

    return render_template(
        "auctions/detail.html",
        page_title=auction.item_name,
        auction=auction,
        now=datetime.now(),
    )


@auctions_bp.route("/auctions/<int:auction_id>/result")
def auction_result(auction_id):
    auction = db.session.get(Auction, auction_id)
    if auction is None:
        abort(404)

    refresh_auction_status(auction)

    if auction.auction_status in ("pending", "rejected"):
        is_owner = (
            current_user.is_authenticated and current_user.user_id == auction.seller_id
        )
        is_admin = current_user.is_authenticated and current_user.role == "admin"
        if not (is_owner or is_admin):
            abort(404)

    return render_template(
        "auctions/result.html",
        page_title=f"Result: {auction.item_name}",
        auction=auction,
    )


@auctions_bp.route("/auctions/<int:auction_id>/bid", methods=["POST"])
@login_required
def place_bid(auction_id):
    bid_amount_raw = request.form.get("bid_amount", "")

    try:
        auction = (
            db.session.query(Auction)
            .filter_by(auction_id=auction_id)
            .with_for_update()
            .first()
        )
        if auction is None:
            db.session.rollback()
            abort(404)

        bid_amount, error = validate_bid(auction, current_user, bid_amount_raw)
        if error:
            # Persist any automatic 'approved' -> 'ended' status transition
            db.session.commit()
            flash(error, "danger")
            return redirect(url_for("auctions.auction_detail", auction_id=auction_id))

        new_bid = Bid(
            auction_id=auction.auction_id,
            user_id=current_user.user_id,
            bid_amount=bid_amount,
        )
        db.session.add(new_bid)
        auction.current_highest_bid = bid_amount
        auction.highest_bidder_id = current_user.user_id
        db.session.commit()

        flash(f"Your bid of ₹{bid_amount:.2f} was placed successfully", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Failed to place bid due to a database error. Please try again.", "danger")

    return redirect(url_for("auctions.auction_detail", auction_id=auction_id))


@auctions_bp.route("/my-bids")
@login_required
def my_bids():
    refresh_expired_auctions()
    bids = (
        Bid.query.filter_by(user_id=current_user.user_id)
        .order_by(Bid.bid_time.desc(), Bid.bid_id.desc())
        .all()
    )
    my_listings = (
        Auction.query.filter_by(seller_id=current_user.user_id)
        .order_by(Auction.auction_id.desc())
        .all()
    )
    return render_template(
        "auctions/my_bids.html",
        page_title="My Bids & Listings",
        bids=bids,
        my_listings=my_listings,
    )


@auctions_bp.route("/auctions/create", methods=["GET", "POST"])
@login_required
def create_auction():
    form_data = {
        "item_name": "",
        "description": "",
        "category": "",
        "starting_price": "",
        "duration_hours": "",
    }

    if request.method == "POST":
        item_name = request.form.get("item_name", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        starting_price_raw = request.form.get("starting_price", "").strip()
        duration_raw = request.form.get("duration_hours", "").strip()

        form_data = {
            "item_name": item_name,
            "description": description,
            "category": category,
            "starting_price": starting_price_raw,
            "duration_hours": duration_raw,
        }

        cleaned, errors = validate_auction_input(
            item_name, description, category, starting_price_raw, duration_raw
        )
        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "auctions/create.html",
                    page_title="Create Auction",
                    categories=CATEGORIES,
                    form_data=form_data,
                ),
                400,
            )

        auction = Auction(
            seller_id=current_user.user_id,
            item_name=cleaned["item_name"],
            description=cleaned["description"],
            category=cleaned["category"],
            starting_price=cleaned["starting_price"],
            current_highest_bid=cleaned["starting_price"],
            highest_bidder_id=None,
            duration_hours=cleaned["duration_hours"],
            start_time=None,
            end_time=None,
            auction_status="pending",
        )
        db.session.add(auction)
        db.session.commit()

        flash("Submitted for admin approval", "success")
        return redirect(url_for("auctions.my_bids") + "#my-listings")

    return render_template(
        "auctions/create.html",
        page_title="Create Auction",
        categories=CATEGORIES,
        form_data=form_data,
    )
