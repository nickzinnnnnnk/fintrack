from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from database.db import db
from models.transaction import Transaction
from models.category import Category
from datetime import datetime, date

transactions_bp = Blueprint('transactions', __name__)


@transactions_bp.route('/receitas')
@login_required
def receitas():
    transactions = Transaction.query.filter_by(
        user_id=current_user.id,
        type='receita'
    ).order_by(Transaction.date.desc()).all()
    return render_template('transactions/list.html', transactions=transactions, tipo='receita')


@transactions_bp.route('/despesas')
@login_required
def despesas():
    transactions = Transaction.query.filter_by(
        user_id=current_user.id,
        type='despesa'
    ).order_by(Transaction.date.desc()).all()
    return render_template('transactions/list.html', transactions=transactions, tipo='despesa')


@transactions_bp.route('/receitas/adicionar', methods=['GET', 'POST'])
@login_required
def add_receita():
    categories = Category.query.filter_by(user_id=current_user.id, type='receita').all()
    today = date.today().isoformat()

    if request.method == 'POST':
        name = request.form.get('name')
        value = float(request.form.get('value', 0))
        category_id = request.form.get('category_id')
        description = request.form.get('description', '')
        date_str = request.form.get('date')
        is_recurring = request.form.get('is_recurring') == '1'
        
        transaction_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else date.today()

        transaction = Transaction(
            name=name,
            value=value,
            type='receita',
            category_id=int(category_id) if category_id else None,
            description=description,
            date=transaction_date,
            is_recurring=is_recurring,
            user_id=current_user.id
        )
        db.session.add(transaction)
        db.session.commit()

        flash('Receita adicionada com sucesso!', 'success')
        return redirect(url_for('transactions.receitas'))

    return render_template('transactions/form.html', tipo='receita', categories=categories, transaction=None, today=today)


@transactions_bp.route('/despesas/adicionar', methods=['GET', 'POST'])
@login_required
def add_despesa():
    categories = Category.query.filter_by(user_id=current_user.id, type='despesa').all()
    today = date.today().isoformat()

    if request.method == 'POST':
        name = request.form.get('name')
        value = float(request.form.get('value', 0))
        category_id = request.form.get('category_id')
        description = request.form.get('description', '')
        date_str = request.form.get('date')
        is_recurring = request.form.get('is_recurring') == '1'
        
        transaction_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else date.today()

        transaction = Transaction(
            name=name,
            value=value,
            type='despesa',
            category_id=int(category_id) if category_id else None,
            description=description,
            date=transaction_date,
            is_recurring=is_recurring,
            user_id=current_user.id
        )
        db.session.add(transaction)
        db.session.commit()

        flash('Despesa adicionada com sucesso!', 'success')
        return redirect(url_for('transactions.despesas'))

    return render_template('transactions/form.html', tipo='despesa', categories=categories, transaction=None, today=today)


@transactions_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def edit(id):
    transaction = Transaction.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    categories = Category.query.filter_by(user_id=current_user.id, type=transaction.type).all()
    today = date.today().isoformat()

    if request.method == 'POST':
        transaction.name = request.form.get('name')
        transaction.value = float(request.form.get('value', 0))
        category_id = request.form.get('category_id')
        transaction.category_id = int(category_id) if category_id else None
        transaction.description = request.form.get('description', '')
        date_str = request.form.get('date')
        transaction.date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else transaction.date
        transaction.is_recurring = request.form.get('is_recurring') == '1'

        db.session.commit()

        flash('Movimentação atualizada com sucesso!', 'success')
        tipo = transaction.type
        return redirect(url_for('transactions.receitas' if tipo == 'receita' else 'transactions.despesas'))

    return render_template('transactions/form.html', tipo=transaction.type, categories=categories, transaction=transaction, today=today)


@transactions_bp.route('/<int:id>/excluir', methods=['POST'])
@login_required
def delete(id):
    transaction = Transaction.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    tipo = transaction.type

    db.session.delete(transaction)
    db.session.commit()

    flash('Movimentação excluída com sucesso!', 'success')
    return redirect(url_for('transactions.receitas' if tipo == 'receita' else 'transactions.despesas'))
