from flask import render_template, redirect, url_for, flash
from ..extensions import db
from ..models import ContactMessage
from . import contact_bp
from .forms import ContactForm

@contact_bp.route("/contact", methods=["GET", "POST"])
def index():
    form = ContactForm()
    if form.validate_on_submit():
        message = ContactMessage(name=form.name.data.strip(), email=form.email.data.strip().lower(),
                                 subject=form.subject.data.strip(), message=form.message.data.strip())
        db.session.add(message)
        db.session.commit()
        flash("Thank you. Your message has been received.", "success")
        return redirect(url_for("contact.index"))
    return render_template("contact/index.html", form=form)
