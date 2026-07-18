from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from database.db import db
from models.category import Category

categories_bp = Blueprint('categories', __name__)


@categories_bp.route('/categorias')
@login_required
def index():
    categories = Category.query.filter_by(user_id=current_user.id).all()
    return render_template('categories/list.html', categories=categories)


@categories_bp.route('/categorias/adicionar', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        name = request.form.get('name')
        type = request.form.get('type')

        if not name or not type:
            flash('Preencha todos os campos.', 'error')
            return render_template('categories/form.html', category=None)

        category = Category(
            name=name,
            type=type,
            user_id=current_user.id
        )
        db.session.add(category)
        db.session.commit()

        flash('Categoria criada com sucesso!', 'success')
        return redirect(url_for('categories.index'))

    return render_template('categories/form.html', category=None)


@categories_bp.route('/categorias/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def edit(id):
    category = Category.query.filter_by(id=id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        category.name = request.form.get('name')
        category.type = request.form.get('type')

        db.session.commit()

        flash('Categoria atualizada com sucesso!', 'success')
        return redirect(url_for('categories.index'))

    return render_template('categories/form.html', category=category)


@categories_bp.route('/categorias/<int:id>/excluir', methods=['POST'])
@login_required
def delete(id):
    category = Category.query.filter_by(id=id, user_id=current_user.id).first_or_404()

    db.session.delete(category)
    db.session.commit()

    flash('Categoria excluída com sucesso!', 'success')
    return redirect(url_for('categories.index'))
