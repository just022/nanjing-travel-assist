# routes/auth.py
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from services import user_service

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _safe_next(value):
    """只接受站内相对路径，避免登录后被跳到外部地址。"""
    if not value:
        return None
    if not value.startswith("/") or value.startswith("//"):
        return None
    return value


def _next_target():
    return _safe_next(request.form.get("next") or request.args.get("next"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        nickname = request.form.get("nickname", "")
        user, msg = user_service.register(username, password, nickname)
        if user:
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(_next_target() or url_for("main.index"))
        flash(msg)
    return render_template("auth.html", mode="register", next_url=_next_target())


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user, msg = user_service.login(username, password)
        if user:
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(_next_target() or url_for("main.index"))
        flash(msg)
    return render_template("auth.html", mode="login", next_url=_next_target())


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.index"))