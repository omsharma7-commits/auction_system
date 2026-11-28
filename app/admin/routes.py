from datetime import datetime, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_

from app.extensions import db
from app.models import Auction, Bid, User
from app.utils import admin_required, refresh_auction_status, refresh_expired_auctions

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/")
@admin_required
def dashboard():
    refresh_expired_auctions()
    stats = {
        "total_users": User.query.count(),
        "pending_auctions": Auction.query.filter_by(auction_status="pending").count(),
        "active_auctions": Auction.query.filter_by(auction_status="approved").count(),
        "total_bids": Bid.query.count(),
    }
    recent_pending = (
        Auction.query.filter_by(auction_status="pending")
        .order_by(Auction.auction_id.desc())
        .limit(5)
        .all()
    )
    return render_template(
        "admin/dashboard.html",
        page_title="Admin Dashboard",
        stats=stats,
        recent_pending=recent_pending,
    )


@admin_bp.route("/auctions")
@admin_required
def pending_auctions():
    refresh_expired_auctions()
    status_filter = request.args.get("status", "pending").strip().lower()
    valid_statuses = ("pending", "approved", "rejected", "ended", "all")
    if status_filter not in valid_statuses:
        status_filter = "pending"

    query = Auction.query
    if status_filter != "all":
        query = query.filter_by(auction_status=status_filter)

    auctions = query.order_by(Auction.auction_id.desc()).all()
    return render_template(
        "admin/pending_auctions.html",
        page_title="Auction Management",
        auctions=auctions,
        status_filter=status_filter,
    )


@admin_bp.route("/auctions/<int:auction_id>")
@admin_required
def review_auction(auction_id):
    auction = db.session.get(Auction, auction_id)
    if auction is None:
        abort(404)
    refresh_auction_status(auction)
    return render_template(
        "admin/review.html",
        page_title=f"Review: {auction.item_name}",
        auction=auction,
    )


@admin_bp.route("/auctions/<int:auction_id>/decision", methods=["POST"])
@admin_required
def auction_decision(auction_id):
    auction = db.session.get(Auction, auction_id)
    if auction is None:
        abort(404)

    if auction.auction_status != "pending":
        flash("This auction has already been reviewed.", "warning")
        return redirect(url_for("admin.review_auction", auction_id=auction_id))

    decision = request.form.get("decision", "").strip().lower()
    if decision == "approve":
        now = datetime.now()
        auction.auction_status = "approved"
        auction.start_time = now
        auction.end_time = now + timedelta(hours=auction.duration_hours)
        db.session.commit()
        flash("Auction approved and is now live!", "success")
    elif decision == "reject":
        auction.auction_status = "rejected"
        db.session.commit()
        flash("Auction rejected.", "info")
    else:
        flash("Invalid decision requested.", "danger")
        return redirect(url_for("admin.review_auction", auction_id=auction_id))

    return redirect(url_for("admin.pending_auctions"))


@admin_bp.route("/users")
@admin_required
def users():
    q = request.args.get("q", "").strip()
    query = User.query
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        query = query.filter(
            or_(
                User.name.ilike(pattern, escape="\\"),
                User.username.ilike(pattern, escape="\\"),
                User.email.ilike(pattern, escape="\\"),
            )
        )
    all_users = query.order_by(User.created_at.desc(), User.user_id.asc()).all()
    return render_template(
        "admin/users.html",
        page_title="User Management",
        users=all_users,
        q=q,
    )


@admin_bp.route("/users/<int:user_id>")
@admin_required
def user_detail(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)

    bids_count = Bid.query.filter_by(user_id=user.user_id).count()
    auctions_count = Auction.query.filter_by(seller_id=user.user_id).count()
    return render_template(
        "admin/user_detail.html",
        page_title=f"User: {user.username}",
        user=user,
        bids_count=bids_count,
        auctions_count=auctions_count,
    )


@admin_bp.route("/users/<int:user_id>/status", methods=["POST"])
@admin_required
def toggle_user_status(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)

    if user.user_id == current_user.user_id:
        flash("You cannot deactivate your own admin account.", "danger")
        return redirect(url_for("admin.users"))

    user.account_status = "inactive" if user.account_status == "active" else "active"
    db.session.commit()
    flash(
        f"User '{user.username}' is now {user.account_status}.",
        "success" if user.account_status == "active" else "warning",
    )

    redirect_to = request.form.get("next", "")
    if redirect_to == "detail":
        return redirect(url_for("admin.user_detail", user_id=user.user_id))
    return redirect(url_for("admin.users"))
