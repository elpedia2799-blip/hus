from flask import render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from ..extensions import db
from ..models import Event, EventRegistration
from . import events_bp

@events_bp.get("/events")
def index():
    events = Event.query.filter_by(is_published=True).order_by(Event.starts_at.asc()).all()
    return render_template("events/index.html", events=events)

@events_bp.get("/events/<slug>")
def detail(slug):
    event = Event.query.filter_by(slug=slug, is_published=True).first_or_404()
    return render_template("events/detail.html", event=event)

@events_bp.post("/events/<int:event_id>/register")
@login_required
def register(event_id):
    event = Event.query.filter_by(id=event_id, is_published=True).first_or_404()
    registration = EventRegistration(user_id=current_user.id, event_id=event.id)
    db.session.add(registration)
    try:
        db.session.commit()
        flash("You are registered for this event.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("You have already registered for this event.", "info")
    return redirect(url_for("events.detail", slug=event.slug))
