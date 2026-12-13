from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, current_user
from flask_mail import Message
from ..extensions import db, mail
from ..models import User, MemberProfile
from . import auth_bp
from .forms import RegistrationForm, LoginForm, RequestResetForm, ResetPasswordForm

def token_for(email, salt):
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"]).dumps(email, salt=salt)

def email_from_token(token, salt, max_age=3600):
    try:
        return URLSafeTimedSerializer(current_app.config["SECRET_KEY"]).loads(token, salt=salt, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None

def send_link(email, subject, endpoint, token, instruction):
    if not current_app.config.get("MAIL_SERVER") or current_app.config.get("MAIL_SUPPRESS_SEND"):
        current_app.logger.info("Email sending is not configured. %s link token: %s", instruction, token)
        return
    link = url_for(endpoint, token=token, _external=True)
    msg = Message(subject, recipients=[email], body=f"{instruction}\n\n{link}\n\nIf you did not request this, ignore this email.")
    mail.send(msg)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("members.dashboard"))
    form = RegistrationForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "warning")
        else:
            user = User(full_name=form.full_name.data.strip(), email=email)
            user.set_password(form.password.data)
            user.profile = MemberProfile(phone=form.phone.data, institution=form.institution.data)
            db.session.add(user)
            db.session.commit()
            token = token_for(email, "verify-email")
            send_link(email, "Verify your HUDÀ account", "auth.verify_email", token, "Verify your email address:")
            flash("Registration successful. Check your email for a verification link. If email is not configured, ask an administrator to verify your account.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)

@auth_bp.get("/verify/<token>")
def verify_email(token):
    email = email_from_token(token, "verify-email")
    if not email:
        flash("That verification link is invalid or has expired.", "danger")
        return redirect(url_for("auth.login"))
    user = User.query.filter_by(email=email).first_or_404()
    user.is_verified = True
    db.session.commit()
    flash("Your email has been verified. You can now sign in.", "success")
    return redirect(url_for("auth.login"))

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("members.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data) and user.is_active_account:
            if not user.is_verified and user.role != "admin":
                flash("Please verify your email before signing in.", "warning")
            else:
                login_user(user, remember=form.remember.data)
                return redirect(request.args.get("next") or url_for("members.dashboard"))
        else:
            flash("Email or password is incorrect.", "danger")
    return render_template("auth/login.html", form=form)

@auth_bp.post("/logout")
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.home"))

@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user:
            token = token_for(user.email, "reset-password")
            send_link(user.email, "Reset your HUDÀ password", "auth.reset_password", token, "Reset your password:")
        flash("If an account exists for that email, a password reset link has been sent.", "info")
        return redirect(url_for("auth.login"))
    return render_template("auth/forgot_password.html", form=form)

@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    email = email_from_token(token, "reset-password")
    if not email:
        flash("That password reset link is invalid or has expired.", "danger")
        return redirect(url_for("auth.forgot_password"))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=email).first_or_404()
        user.set_password(form.password.data)
        db.session.commit()
        flash("Your password has been updated. Sign in to continue.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html", form=form)
