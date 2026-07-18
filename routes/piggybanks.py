from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from database.db import db
from models.piggybank import PiggyBank
from models.transaction import Transaction
from datetime import datetime

piggybanks_bp = Blueprint('piggybanks', __name__)


@piggybanks_bp.route('/cofrinhos')
@login_required
def index():
    piggy_banks = PiggyBank.query.filter_by(user_id=current_user.id).order_by(PiggyBank.created_at.desc()).all()
    total_guardado = sum(pb.current_value for pb in piggy_banks)
    return render_template('piggybanks/list.html', piggy_banks=piggy_banks, total_guardado=total_guardado)


@piggybanks_bp.route('/cofrinhos/adicionar', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        name = request.form.get('name')
        current_value = float(request.form.get('current_value', 0))
        target_value = float(request.form.get('target_value', 0))
        description = request.form.get('description', '')

        piggy_bank = PiggyBank(
            name=name,
            current_value=current_value,
            target_value=target_value,
            description=description,
            user_id=current_user.id
        )
        db.session.add(piggy_bank)
        db.session.commit()

        flash('Cofrinho criado com sucesso!', 'success')
        return redirect(url_for('piggybanks.index'))

    return render_template('piggybanks/form.html', piggy_bank=None)


@piggybanks_bp.route('/cofrinhos/<int:id>')
@login_required
def view(id):
    piggy_bank = PiggyBank.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    return render_template('piggybanks/view.html', piggy_bank=piggy_bank)


@piggybanks_bp.route('/cofrinhos/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def edit(id):
    piggy_bank = PiggyBank.query.filter_by(id=id, user_id=current_user.id).first_or_404()

    if request.method == 'POST':
        piggy_bank.name = request.form.get('name')
        piggy_bank.target_value = float(request.form.get('target_value', 0))
        piggy_bank.description = request.form.get('description', '')

        db.session.commit()

        flash('Cofrinho atualizado com sucesso!', 'success')
        return redirect(url_for('piggybanks.index'))

    return render_template('piggybanks/form.html', piggy_bank=piggy_bank)


@piggybanks_bp.route('/cofrinhos/<int:id>/adicionar', methods=['POST'])
@login_required
def add_money(id):
    piggy_bank = PiggyBank.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    amount = float(request.form.get('amount', 0))

    if amount <= 0:
        flash('O valor deve ser maior que zero.', 'error')
        return redirect(url_for('piggybanks.view', id=id))

    # Check if user has enough balance
    receitas = db.session.query(db.func.coalesce(db.func.sum(Transaction.value), 0)).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'receita'
    ).scalar()

    despesas = db.session.query(db.func.coalesce(db.func.sum(Transaction.value), 0)).filter(
        Transaction.user_id == current_user.id,
        Transaction.type == 'despesa'
    ).scalar()

    total_guardado = db.session.query(db.func.coalesce(db.func.sum(PiggyBank.current_value), 0)).filter(
        PiggyBank.user_id == current_user.id
    ).scalar()

    saldo_disponivel = float(receitas) - float(despesas) - float(total_guardado)

    if amount > saldo_disponivel:
        flash('Saldo insuficiente para esta transferência.', 'error')
        return redirect(url_for('piggybanks.view', id=id))

    piggy_bank.current_value += amount
    db.session.commit()

    flash(f'R$ {amount:.2f} adicionado ao cofrinho!', 'success')
    return redirect(url_for('piggybanks.view', id=id))


@piggybanks_bp.route('/cofrinhos/<int:id>/retirar', methods=['POST'])
@login_required
def withdraw_money(id):
    piggy_bank = PiggyBank.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    amount = float(request.form.get('amount', 0))

    if amount <= 0:
        flash('O valor deve ser maior que zero.', 'error')
        return redirect(url_for('piggybanks.view', id=id))

    if amount > piggy_bank.current_value:
        flash('Valor maior que o disponível no cofrinho.', 'error')
        return redirect(url_for('piggybanks.view', id=id))

    piggy_bank.current_value -= amount
    db.session.commit()

    flash(f'R$ {amount:.2f} retirado do cofrinho!', 'success')
    return redirect(url_for('piggybanks.view', id=id))


@piggybanks_bp.route('/cofrinhos/<int:id>/excluir', methods=['POST'])
@login_required
def delete(id):
    piggy_bank = PiggyBank.query.filter_by(id=id, user_id=current_user.id).first_or_404()

    db.session.delete(piggy_bank)
    db.session.commit()

    flash('Cofrinho excluído com sucesso!', 'success')
    return redirect(url_for('piggybanks.index'))
