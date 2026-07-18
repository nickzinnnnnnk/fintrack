from flask import Blueprint, render_template, request, jsonify, session
from flask_login import login_required, current_user
from database.db import db
from models.transaction import Transaction
from models.category import Category
from models.piggybank import PiggyBank
from datetime import datetime, timedelta
from collections import defaultdict
import os

ai_bp = Blueprint('ai', __name__)


def get_user_financial_context():
    """Busca dados financeiros do usuário para contexto da IA."""
    now = datetime.now()
    start_of_month = now.replace(day=1).date()
    three_months_ago = (now - timedelta(days=90)).date()
    six_months_ago = (now - timedelta(days=180)).date()

    transactions = Transaction.query.filter(
        Transaction.user_id == current_user.id,
        Transaction.date >= six_months_ago
    ).order_by(Transaction.date.desc()).all()

    receitas = [t for t in transactions if t.type == 'receita' and t.date >= start_of_month]
    despesas = [t for t in transactions if t.type == 'despesa' and t.date >= start_of_month]

    total_receitas = sum(t.value for t in receitas)
    total_despesas = sum(t.value for t in despesas)
    saldo = total_receitas - total_despesas

    despesas_por_categoria = defaultdict(float)
    for t in despesas:
        cat_name = t.category.name if t.category else 'Sem categoria'
        despesas_por_categoria[cat_name] += t.value

    top_despesas = sorted(
        [{'nome': t.name, 'valor': t.value, 'data': t.date.strftime('%d/%m/%Y')} for t in despesas],
        key=lambda x: x['valor'],
        reverse=True
    )[:5]

    receitas_por_mes = defaultdict(float)
    despesas_por_mes = defaultdict(float)
    for t in transactions:
        mes = t.date.strftime('%m/%Y')
        if t.type == 'receita':
            receitas_por_mes[mes] += t.value
        else:
            despesas_por_mes[mes] += t.value

    historico_meses = []
    for mes in sorted(set(list(receitas_por_mes.keys()) + list(despesas_por_mes.keys())))[-3:]:
        historico_meses.append({
            'mes': mes,
            'receitas': round(receitas_por_mes.get(mes, 0), 2),
            'despesas': round(despesas_por_mes.get(mes, 0), 2)
        })

    cofrinhos = PiggyBank.query.filter_by(user_id=current_user.id).all()
    cofrinhos_data = [
        {'nome': c.name, 'atual': c.current_value, 'meta': c.target_value, 'progresso': round(c.progress)}
        for c in cofrinhos
    ]

    return {
        'username': current_user.username,
        'periodo': now.strftime('%m/%Y'),
        'resumo': {
            'receitas': round(total_receitas, 2),
            'despesas': round(total_despesas, 2),
            'saldo': round(saldo, 2),
            'economia': round(total_receitas - total_despesas, 2)
        },
        'despesas_por_categoria': dict(despesas_por_categoria),
        'top_despesas': top_despesas,
        'historico': historico_meses,
        'cofrinhos': cofrinhos_data,
        'qtd_transacoes_mes': len(receitas) + len(despesas)
    }


SYSTEM_PROMPT = """Você é o assistente financeiro do FinTrack, um app de gerenciamento financeiro pessoal.

Seu papel é ajudar o usuário a entender melhor suas finanças, dar dicas práticas e personalizadas baseadas nos dados reais dele.

Regras:
- Seja direto e prático, em português brasileiro
- Use os dados financeiros fornecidos para dar conselhos específicos
- Quando mencionar valores, formate como R$ X.XXX,XX
- Seja encorajador mas honesto
- Nunca invente dados, use apenas o que está no contexto
- Respostas devem ser concisas (máximo 3-4 parágrafos)
- Use emojis com moderação para tornar a conversa amigável
- Quando apropriado, sugira ações concretas no app (ex: "tente reduzir gastos com X")

Se o usuário perguntar sobre algo não relacionado a finanças, redirecione gentilmente para o tema financeiro."""


@ai_bp.route('/ai')
@login_required
def index():
    return render_template('ai/index.html')


@ai_bp.route('/ai/chat', methods=['POST'])
@login_required
def chat():
    try:
        import groq
    except ImportError:
        return jsonify({'error': 'Biblioteca groq não instalada. Execute: pip install groq'}), 500

    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        return jsonify({'error': 'Chave da API Groq não configurada. Adicione GROQ_API_KEY no .env'}), 500

    data = request.get_json()
    user_message = data.get('message', '').strip()
    mode = data.get('mode', 'chat')

    if not user_message:
        return jsonify({'error': 'Mensagem não pode estar vazia.'}), 400

    financial_context = get_user_financial_context()

    mode_prompts = {
        'chat': "Responda à pergunta do usuário sobre suas finanças.",
        'analysis': "Analise os dados financeiros abaixo e forneça insights detalhados. Identifique padrões, pontos fortes e fracos. Formate com tópicos.",
        'tips': "Com base nos dados financeiros, forneça 3-5 dicas personalizadas e práticas para melhorar a situação financeira do usuário. Seja específico com valores.",
        'projection': "Com base no histórico dos últimos meses, faça uma projeção para os próximos 2-3 meses. Estime receitas, despesas e saldo. Seja realista."
    }

    system_message = f"""{SYSTEM_PROMPT}

DADOS FINANCEIROS DO USUÁRIO ({financial_context['username']}) - Período: {financial_context['periodo']}:

RESUMO DO MÊS:
- Receitas: R$ {financial_context['resumo']['receitas']:,.2f}
- Despesas: R$ {financial_context['resumo']['despesas']:,.2f}
- Saldo: R$ {financial_context['resumo']['saldo']:,.2f}
- Total de transações: {financial_context['qtd_transacoes_mes']}

DESPESAS POR CATEGORIA:
{chr(10).join(f'- {cat}: R$ {val:,.2f}' for cat, val in financial_context['despesas_por_categoria'].items()) or '- Sem dados'}

TOP 5 MAIORES DESPESAS:
{chr(10).join(f'- {d["nome"]}: R$ {d["valor"]:,.2f} ({d["data"]})' for d in financial_context['top_despesas']) or '- Sem dados'}

HISTÓRICO RECENTE:
{chr(10).join(f'- {h["mes"]}: Receitas R$ {h["receitas"]:,.2f} | Despesas R$ {h["despesas"]:,.2f}' for h in financial_context['historico']) or '- Sem histórico'}

COFRINHOS:
{chr(10).join(f'- {c["nome"]}: R$ {c["atual"]:,.2f} de R$ {c["meta"]:,.2f} ({c["progresso"]}%)' for c in financial_context['cofrinhos']) or '- Sem cofrinhos'}

INSTRUÇÃO: {mode_prompts.get(mode, mode_prompts['chat'])}"""

    if 'chat_history' not in session:
        session['chat_history'] = []

    messages = [{"role": "system", "content": system_message}]

    for msg in session['chat_history'][-10:]:
        messages.append({"role": msg['role'], "content": msg['content']})

    messages.append({"role": "user", "content": user_message})

    try:
        client = groq.Groq(api_key=api_key)
        chat_completion = client.chat.completions.create(
            messages=messages,
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=1024
        )

        assistant_response = chat_completion.choices[0].message.content

        session['chat_history'].append({"role": "user", "content": user_message})
        session['chat_history'].append({"role": "assistant", "content": assistant_response})
        session.modified = True

        return jsonify({
            'response': assistant_response,
            'context': {
                'receitas': financial_context['resumo']['receitas'],
                'despesas': financial_context['resumo']['despesas'],
                'saldo': financial_context['resumo']['saldo']
            }
        })

    except Exception as e:
        return jsonify({'error': f'Erro ao comunicar com a IA: {str(e)}'}), 500


@ai_bp.route('/ai/clear', methods=['POST'])
@login_required
def clear_chat():
    session.pop('chat_history', None)
    return jsonify({'success': True})


@ai_bp.route('/ai/quick-actions', methods=['POST'])
@login_required
def quick_actions():
    try:
        import groq
    except ImportError:
        return jsonify({'error': 'Biblioteca groq não instalada.'}), 500

    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        return jsonify({'error': 'Chave da API não configurada.'}), 500

    data = request.get_json()
    action = data.get('action', '')
    financial_context = get_user_financial_context()

    action_map = {
        'health_check': f"""Analise a saúde financeira de {financial_context['username']} com base nestes dados:
Receitas: R$ {financial_context['resumo']['receitas']:,.2f}
Despesas: R$ {financial_context['resumo']['despesas']:,.2f}
Saldo: R$ {financial_context['resumo']['saldo']:,.2f}

Dê uma nota de 1 a 10 e explique brevemente por quê. Seja direto.""",

        'biggest_expense': f"As maiores despesas de {financial_context['username']} este mês são:
{chr(10).join(f'- {d['nome']}: R$ {d['valor']:,.2f}' for d in financial_context['top_despesas'])}

Esses valores são preocupantes? O que fazer sobre isso? Responda em 2-3 frases.",

        'savings_tip': f"Dê uma dica rápida e específica de economia para {financial_context['username']}.
Despesas do mês: R$ {financial_context['resumo']['despesas']:,.2f}
Cofrinhos: {len(financial_context['cofrinhos'])} ativos

Seja prático e objetivo, máximo 3 frases.",

        'monthly_review': f"Faça um mini review do mês de {financial_context['username']}:
Receitas: R$ {financial_context['resumo']['receitas']:,.2f}
Despesas: R$ {financial_context['resumo']['despesas']:,.2f}
Categorias com mais gasto: {', '.join(financial_context['despesas_por_categoria'].keys()) if financial_context['despesas_por_categoria'] else 'N/A'}

Resuma em 4-5 linhas com pontos positivos e negativos."
    }

    prompt = action_map.get(action)
    if not prompt:
        return jsonify({'error': 'Ação desconhecida.'}), 400

    try:
        client = groq.Groq(api_key=api_key)
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=512
        )

        return jsonify({'response': chat_completion.choices[0].message.content})

    except Exception as e:
        return jsonify({'error': f'Erro: {str(e)}'}), 500
