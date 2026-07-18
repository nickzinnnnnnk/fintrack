from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from database.db import db
from models.goal import Goal
from datetime import datetime

goals_bp = Blueprint('goals', __name__)


@goals_bp.route('/metas')
@login_required
def index():
    goals = Goal.query.filter_by(user_id=current_user.id).order_by(Goal.created_at.desc()).all()
    return render_template('goals/list.html', goals=goals)


@goals_bp.route('/metas/adicionar', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        name = request.form.get('name')
        target_value = float(request.form.get('target_value', 0))
        deadline_str = request.form.get('deadline')
        deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date() if deadline_str else None

        goal = Goal(
            name=name,
            target_value=target_value,
            deadline=deadline,
            user_id=current_user.id
        )
        db.session.add(goal)
        db.session.commit()

        flash('Meta criada com sucesso!', 'success')
        return redirect(url_for('goals.index'))

    return render_template('goals/form.html', goal=None)


@goals_bp.route('/metas/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def edit(id):
    goal = Goal.query.filter_by(id=id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        goal.name = request.form.get('name')
        goal.target_value = float(request.form.get('target_value', 0))
        goal.current_value = float(request.form.get('current_value', 0))
        deadline_str = request.form.get('deadline')
        goal.deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date() if deadline_str else None

        db.session.commit()

        flash('Meta atualizada com sucesso!', 'success')
        return redirect(url_for('goals.index'))

    return render_template('goals/form.html', goal=goal)


@goals_bp.route('/metas/<int:id>/excluir', methods=['POST'])
@login_required
def delete(id):
    goal = Goal.query.filter_by(id=id, user_id=current_user.id).first_or_404()

    db.session.delete(goal)
    db.session.commit()

    flash('Meta excluída com sucesso!', 'success')
    return redirect(url_for('goals.index'))
