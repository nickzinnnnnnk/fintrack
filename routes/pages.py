from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from database.db import db
from models.transaction import Transaction
from models.category import Category
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from sqlalchemy import func

pages_bp = Blueprint('pages', __name__)


@pages_bp.route('/relatorios')
@login_required
def reports():
    user_id = current_user.id

    # Current month
    today = datetime.utcnow().date()
    month_start = today.replace(day=1)
    if month_start.month == 12:
        month_end = month_start.replace(year=month_start.year+1, month=1) - timedelta(days=1)
    else:
        month_end = month_start.replace(month=month_start.month+1) - timedelta(days=1)

    # Monthly totals
    total_receitas = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
        Transaction.user_id == user_id,
        Transaction.type == 'receita',
        Transaction.date >= month_start,
        Transaction.date <= month_end
    ).scalar()

    total_despesas = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
        Transaction.user_id == user_id,
        Transaction.type == 'despesa',
        Transaction.date >= month_start,
        Transaction.date <= month_end
    ).scalar()

    # Top spending category
    top_category = db.session.query(
        Category.name,
        func.sum(Transaction.value)
    ).join(Transaction).filter(
        Transaction.user_id == user_id,
        Transaction.type == 'despesa',
        Transaction.date >= month_start,
        Transaction.date <= month_end
    ).group_by(Category.name).order_by(func.sum(Transaction.value).desc()).first()

    # Best month (last 12 months)
    best_month = None
    best_balance = float('-inf')

    for i in range(12):
        check_date = today - timedelta(days=i*30)
        m_start = check_date.replace(day=1)
        if m_start.month == 12:
            m_end = m_start.replace(year=m_start.year+1, month=1) - timedelta(days=1)
        else:
            m_end = m_start.replace(month=m_start.month+1) - timedelta(days=1)

        rec = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'receita',
            Transaction.date >= m_start,
            Transaction.date <= m_end
        ).scalar()

        desp = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'despesa',
            Transaction.date >= m_start,
            Transaction.date <= m_end
        ).scalar()

        balance = float(rec) - float(desp)
        if balance > best_balance and (float(rec) > 0 or float(desp) > 0):
            best_balance = balance
            best_month = m_start.strftime('%B/%Y')

    data = {
        'month_name': month_start.strftime('%B/%Y'),
        'total_receitas': total_receitas,
        'total_despesas': total_despesas,
        'saldo': float(total_receitas) - float(total_despesas),
        'top_category': top_category[0] if top_category else 'Nenhuma',
        'top_category_value': top_category[1] if top_category else 0,
        'best_month': best_month or 'Sem dados',
        'best_balance': best_balance if best_balance > float('-inf') else 0
    }

    return render_template('pages/reports.html', data=data)


@pages_bp.route('/configuracoes', methods=['GET', 'POST'])
@login_required
def settings():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'change_password':
            current_password = request.form.get('current_password')
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')

            if not current_user.check_password(current_password):
                flash('Senha atual incorreta.', 'error')
            elif new_password != confirm_password:
                flash('As novas senhas não coincidem.', 'error')
            elif len(new_password) < 6:
                flash('A nova senha deve ter pelo menos 6 caracteres.', 'error')
            else:
                current_user.password_hash = generate_password_hash(new_password)
                db.session.commit()
                flash('Senha alterada com sucesso!', 'success')

        return redirect(url_for('pages.settings'))

    return render_template('pages/settings.html')
