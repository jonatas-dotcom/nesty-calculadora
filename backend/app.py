import os
from datetime import timedelta

from flask import Flask, request, jsonify, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User

# ── App Setup ──
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'nesty-dev-secret-key-change-in-prod'
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(PROJECT_DIR, 'nesty.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

db.init_app(app)

with app.app_context():
    db.create_all()


# ── Serve front-end ──
@app.route('/')
def index():
    return send_file(os.path.join(PROJECT_DIR, 'index.html'))


# ── API: Register ──
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}

    nome = (data.get('nome') or '').strip()
    email = (data.get('email') or '').strip().lower()
    telefone = (data.get('telefone') or '').strip() or None
    empresa = (data.get('empresa') or '').strip() or None
    senha = data.get('senha') or ''

    # Validations
    if not nome or len(nome) < 3:
        return jsonify(ok=False, field='nome', msg='Informe seu nome completo'), 400

    if not email or '@' not in email:
        return jsonify(ok=False, field='email', msg='Informe um e-mail válido'), 400

    if len(senha) < 6:
        return jsonify(ok=False, field='senha', msg='Mínimo de 6 caracteres'), 400

    # Check duplicate
    if User.query.filter_by(email=email).first():
        return jsonify(ok=False, field='email', msg='Este e-mail já está cadastrado'), 409

    # Create user
    user = User(
        nome=nome,
        email=email,
        telefone=telefone,
        empresa=empresa,
        senha_hash=generate_password_hash(senha, method='pbkdf2:sha256'),
    )
    db.session.add(user)
    db.session.commit()

    # Set session
    session.permanent = True
    session['user_id'] = user.id

    return jsonify(ok=True, user=user.to_dict()), 201


# ── API: Login ──
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get('email') or '').strip().lower()
    senha = data.get('senha') or ''

    if not email or '@' not in email:
        return jsonify(ok=False, field='email', msg='Informe um e-mail válido'), 400

    user = User.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.senha_hash, senha):
        return jsonify(ok=False, field='senha', msg='Senha incorreta ou conta não encontrada'), 401

    session.permanent = True
    session['user_id'] = user.id

    return jsonify(ok=True, user=user.to_dict())


# ── API: Logout ──
@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify(ok=True)


# ── API: Current session ──
@app.route('/api/me', methods=['GET'])
def me():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify(ok=False)

    user = User.query.get(user_id)
    if not user:
        session.clear()
        return jsonify(ok=False)

    return jsonify(ok=True, user=user.to_dict())


# ── Run ──
if __name__ == '__main__':
    app.run(debug=False, port=5000)
