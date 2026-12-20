from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from . import db
from .auth import login_required
from .models import Category, Task

bp = Blueprint("tasks", __name__)


@bp.route("/tasks")
@login_required
def list_tasks():
    user_id = session["user_id"]
    query = Task.query.filter_by(user_id=user_id)
    category_id = request.args.get("category", type=int)
    if category_id:
        query = query.filter_by(category_id=category_id)
    tasks = query.order_by(Task.id.desc()).all()
    categories = Category.query.filter_by(user_id=user_id).all()
    return render_template("tasks.html", tasks=tasks, categories=categories)


@bp.route("/tasks/add", methods=["POST"])
@login_required
def add_task():
    user_id = session["user_id"]
    title = request.form.get("title", "").strip()
    if not title:
        flash("Task title is required.")
        return redirect(url_for("tasks.list_tasks"))

    category_id = request.form.get("category_id", type=int)
    if category_id and not Category.query.filter_by(id=category_id, user_id=user_id).first():
        category_id = None

    db.session.add(Task(title=title, user_id=user_id, category_id=category_id))
    db.session.commit()
    return redirect(url_for("tasks.list_tasks"))


@bp.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=session["user_id"]).first_or_404()
    task.done = not task.done
    db.session.commit()
    return redirect(url_for("tasks.list_tasks"))


@bp.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=session["user_id"]).first_or_404()
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for("tasks.list_tasks"))