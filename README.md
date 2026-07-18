# FinTrack 🐷

Sistema moderno de gerenciamento financeiro pessoal e familiar.

## Funcionalidades

- **Dashboard** com gráficos e indicadores financeiros
- **Receitas e Despesas** com CRUD completo
- **Categorias** para organizar transações
- **Cofrinhos** para guardar dinheiro
- **Relatórios** mensais
- **Configurações** da conta
- **PWA** - Instalável no celular

## Tecnologias

- **Backend:** Flask (Python)
- **Banco de Dados:** PostgreSQL
- **Frontend:** HTML, CSS, JavaScript
- **Gráficos:** Chart.js
- **Deploy:** Render

## Instalação

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/fintrack.git
cd fintrack
```

### 2. Crie um ambiente virtual

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

Copie o arquivo `.env.example` para `.env` e preencha os valores:

```bash
cp .env.example .env
```

### 5. Execute o projeto

```bash
python app.py
```

Acesse: http://localhost:5000

## Deploy no Render

### 1. Crie uma conta no Render

Acesse https://render.com e crie uma conta gratuita.

### 2. Crie um banco PostgreSQL

- Clique em "New" → "PostgreSQL"
- Preencha os dados
- Copie a URL do banco

### 3. Crie o Web Service

- Clique em "New" → "Web Service"
- Conecte seu repositório GitHub
- Configure:
  - **Build Command:** `pip install -r requirements.txt`
  - **Start Command:** `gunicorn app:app`
  - **Environment Variables:**
    - `DATABASE_URL`: URL do PostgreSQL
    - `SECRET_KEY`: Chave secreta aleatória
    - `FLASK_ENV`: production

### 4. Deploy

O Render fará o deploy automaticamente. Acesse o link fornecido.

## Estrutura do Projeto

```
FinTrack/
├── app.py                 # Aplicação principal
├── config/               # Configurações
│   └── settings.py
├── database/             # Conexão com banco
│   └── db.py
├── models/               # Modelos de dados
│   ├── user.py
│   ├── category.py
│   ├── transaction.py
│   └── piggybank.py
├── routes/               # Rotas da aplicação
│   ├── auth.py
│   ├── dashboard.py
│   ├── transactions.py
│   ├── categories.py
│   ├── piggybanks.py
│   └── pages.py
├── templates/            # Templates HTML
│   ├── base.html
│   ├── dashboard.html
│   └── ...
├── static/               # Arquivos estáticos
│   ├── css/
│   ├── js/
│   └── icons/
├── requirements.txt      # Dependências
├── .env.example          # Variáveis de ambiente
└── README.md             # Este arquivo
```

## Segurança

- Senhas criptografadas com Werkzeug
- Proteção CSRF ativa
- Sessões seguras
- Variáveis sensíveis em `.env`
- Headers de segurança HTTP

## Licença

MIT License

---

Desenvolvido com ❤️ para ajudar você a controlar suas finanças.
=======
# fintrack
 Sistema de gerenciamento financeiro, feito com IA
