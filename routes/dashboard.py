from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from database.db import db
from models.transaction import Transaction
from models.category import Category
from models.piggybank import PiggyBank
from datetime import datetime, timedelta, date
from sqlalchemy import func, or_, and_, extract

dashboard_bp = Blueprint('dashboard', __name__)


def get_date_range(period):
    today = date.today()
    if period == 'today':
        return today, today
    elif period == 'week':
        # Last 7 days + next 7 days (for scheduled transactions)
        start = today - timedelta(days=6)
        end = today + timedelta(days=7)
        return start, end
    elif period == 'month':
        start = today.replace(day=1)
        # End of month or today + 30 days
        if today.month == 12:
            end = today.replace(year=today.year+1, month=1, day=1) - timedelta(days=1)
        else:
            end = today.replace(month=today.month+1, day=1) - timedelta(days=1)
        return start, end
    elif period == '6months':
        start = today - timedelta(days=180)
        end = today + timedelta(days=30)  # Include future scheduled
        return start, end
    elif period == 'year':
        start = today.replace(month=1, day=1)
        end = today.replace(month=12, day=31)
        return start, end
    return None, None


def get_transaction_filter(user_id, start_date, end_date, period):
    """Build filter for transactions considering recurring ones."""
    today = date.today()
    
    if period == 'today':
        # For "today": show transactions from today + recurring that already happened this month
        return or_(
            # Regular transactions from today
            and_(
                Transaction.user_id == user_id,
                Transaction.date == today,
                Transaction.is_recurring == False
            ),
            # Recurring transactions that already happened this month (day <= today)
            and_(
                Transaction.user_id == user_id,
                Transaction.is_recurring == True,
                Transaction.date <= today,
                extract('day', Transaction.date) <= today.day
            )
        )
    elif period == 'week':
        # For "7 dias": show transactions in range + recurring that already happened this month
        return or_(
            # Regular transactions in the date range
            and_(
                Transaction.user_id == user_id,
                Transaction.date >= start_date,
                Transaction.date <= end_date,
                Transaction.is_recurring == False
            ),
            # Recurring transactions that already happened this month
            and_(
                Transaction.user_id == user_id,
                Transaction.is_recurring == True,
                Transaction.date <= today,
                extract('day', Transaction.date) <= today.day
            )
        )
    else:
        # For other periods: normal date range filter
        return and_(
            Transaction.user_id == user_id,
            Transaction.date >= start_date,
            Transaction.date <= end_date
        )


@dashboard_bp.route('/')
@login_required
def index():
    user_id = current_user.id
    period = request.args.get('period', 'month')
    start_date, end_date = get_date_range(period)
    today = date.today()

    # Get transactions with recurring logic
    filter_condition = get_transaction_filter(user_id, start_date, end_date, period)
    
    ultimas_movimentacoes = Transaction.query.filter(
        filter_condition
    ).order_by(Transaction.date.desc(), Transaction.id.desc()).limit(10).all()

    # Calculate totals based on period - use filter for today and week
    if period in ['today', 'week']:
        # For today and week: use filter that includes recurring transactions
        receitas_total = db.session.query(
            func.coalesce(func.sum(Transaction.value), 0)
        ).filter(
            filter_condition,
            Transaction.type == 'receita'
        ).scalar()

        despesas_total = db.session.query(
            func.coalesce(func.sum(Transaction.value), 0)
        ).filter(
            filter_condition,
            Transaction.type == 'despesa'
        ).scalar()
    else:
        # For other periods: normal calculation
        receitas_total = db.session.query(
            func.coalesce(func.sum(Transaction.value), 0)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'receita',
            Transaction.date >= start_date,
            Transaction.date <= end_date
        ).scalar()

        despesas_total = db.session.query(
            func.coalesce(func.sum(Transaction.value), 0)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'despesa',
            Transaction.date >= start_date,
            Transaction.date <= end_date
        ).scalar()

    saldo = receitas_total - despesas_total

    # Previous period comparison
    if start_date and end_date:
        period_length = (end_date - start_date).days
        prev_start = start_date - timedelta(days=period_length)
        prev_end = start_date - timedelta(days=1)

        prev_receitas = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'receita',
            Transaction.date >= prev_start,
            Transaction.date <= prev_end
        ).scalar()

        prev_despesas = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'despesa',
            Transaction.date >= prev_start,
            Transaction.date <= prev_end
        ).scalar()

        prev_saldo = prev_receitas - prev_despesas
    else:
        prev_receitas = 0
        prev_despesas = 0
        prev_saldo = 0

    # Percentage changes
    receitas_change = ((receitas_total - prev_receitas) / prev_receitas * 100) if prev_receitas > 0 else None
    despesas_change = ((despesas_total - prev_despesas) / prev_despesas * 100) if prev_despesas > 0 else None
    saldo_change = ((saldo - prev_saldo) / abs(prev_saldo) * 100) if prev_saldo != 0 else None

    # Chart data - Monthly data for last 6 months
    chart_labels = []
    chart_receitas = []
    chart_despesas = []

    for i in range(5, -1, -1):
        month_date = today.replace(day=1) - timedelta(days=i*30)
        month_start = month_date.replace(day=1)
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year+1, month=1) - timedelta(days=1)
        else:
            month_end = month_start.replace(month=month_start.month+1) - timedelta(days=1)

        rec = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'receita',
            Transaction.date >= month_start,
            Transaction.date <= month_end
        ).scalar()

        desp = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'despesa',
            Transaction.date >= month_start,
            Transaction.date <= month_end
        ).scalar()

        chart_labels.append(month_start.strftime('%b/%Y'))
        chart_receitas.append(float(rec))
        chart_despesas.append(float(desp))

    # Expenses by category
    category_data = db.session.query(
        Category.name,
        func.coalesce(func.sum(Transaction.value), 0)
    ).join(Transaction, Transaction.category_id == Category.id).filter(
        Transaction.user_id == user_id,
        Transaction.type == 'despesa',
        Transaction.date >= start_date if start_date else True,
        Transaction.date <= end_date if end_date else True
    ).group_by(Category.name).all()

    category_labels = [item[0] for item in category_data] if category_data else ['Sem dados']
    category_values = [float(item[1]) for item in category_data] if category_data else [1]

    # Balance evolution (last 6 months)
    balance_labels = []
    balance_values = []
    cumulative = 0

    for i in range(5, -1, -1):
        month_date = today.replace(day=1) - timedelta(days=i*30)
        month_start = month_date.replace(day=1)
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year+1, month=1) - timedelta(days=1)
        else:
            month_end = month_start.replace(month=month_start.month+1) - timedelta(days=1)

        rec = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'receita',
            Transaction.date >= month_start,
            Transaction.date <= month_end
        ).scalar()

        desp = db.session.query(func.coalesce(func.sum(Transaction.value), 0)).filter(
            Transaction.user_id == user_id,
            Transaction.type == 'despesa',
            Transaction.date >= month_start,
            Transaction.date <= month_end
        ).scalar()

        cumulative += float(rec) - float(desp)
        balance_labels.append(month_start.strftime('%b/%Y'))
        balance_values.append(round(cumulative, 2))

    # Piggy Bank data
    total_guardado = db.session.query(func.coalesce(func.sum(PiggyBank.current_value), 0)).filter(
        PiggyBank.user_id == user_id
    ).scalar()

    patrimonio_total = float(saldo) + float(total_guardado)
    saldo_disponivel = float(saldo) - float(total_guardado)

    data = {
        'saldo': saldo,
        'receitas': receitas_total,
        'despesas': despesas_total,
        'economia': saldo,
        'period': period,
        'receitas_change': receitas_change,
        'despesas_change': despesas_change,
        'saldo_change': saldo_change,
        'ultimas_movimentacoes': ultimas_movimentacoes,
        'chart_labels': chart_labels,
        'chart_receitas': chart_receitas,
        'chart_despesas': chart_despesas,
        'category_labels': category_labels,
        'category_values': category_values,
        'balance_labels': balance_labels,
        'balance_values': balance_values,
        'total_guardado': total_guardado,
        'patrimonio_total': patrimonio_total,
        'saldo_disponivel': saldo_disponivel
    }
    return render_template('dashboard.html', data=data)
