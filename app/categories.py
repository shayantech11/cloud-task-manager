from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from . import db
from .auth import login_required
from .models import Category, Task

bp = Blueprint("categories", __name__)


@bp.route("/categories")
@login_required
def list_categories():
    categories = Category.query.filter_by(user_id=session["user_id"]).all()
    return render_template("categories.html", categories=categories)


@bp.route("/categories/add", methods=["POST"])
@login_required
def add_category():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Category name is required.")
    else:
        db.session.add(Category(name=name, user_id=session["user_id"]))
        db.session.commit()
    return redirect(url_for("categories.list_categories"))


@bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@login_required
def delete_category(category_id):
    user_id = session["user_id"]
    category = Category.query.filter_by(id=category_id, user_id=user_id).first_or_404()
    Task.query.filter_by(category_id=category.id, user_id=user_id).update({"category_id": None})
    db.session.delete(category)
    db.session.commit()
    return redirect(url_for("categories.list_categories"))