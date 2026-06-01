from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from datetime import datetime, timedelta
from functools import wraps
import bcrypt
import jwt as pyjwt
import os
import sqlite3

app = Flask(__name__)

# Конфигурация
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///diary.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-super-secret-key-change-this-in-production-12345'
app.config['JWT_SECRET_KEY'] = 'jwt-secret-key-change-this-67890'
app.config['JWT_EXPIRATION_HOURS'] = 24

# Инициализация базы данных
db = SQLAlchemy(app)
migrate = Migrate(app, db)


# Функция для проверки существования колонки
def column_exists(table_name, column_name):
    """Проверяет существует ли колонка в таблице"""
    db_path = 'instance/diary.db'
    if not os.path.exists(db_path):
        return False

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [column[1] for column in cursor.fetchall()]
        conn.close()
        return column_name in columns
    except Exception:
        return False


# Модель Users
class Users(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    token = db.Column(db.String(500), nullable=True)
    token_created_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<User {self.username}>'

    def set_password(self, password):
        """Хеширование пароля"""
        salt = bcrypt.gensalt()
        self.password = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    def check_password(self, password):
        """Проверка пароля"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password.encode('utf-8'))

    def generate_token(self):
        """Генерация JWT токена"""
        payload = {
            'user_id': self.id,
            'username': self.username,
            'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS']),
            'iat': datetime.utcnow()
        }
        token = jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        self.token = token
        self.token_created_at = datetime.utcnow()
        db.session.commit()
        return token

    def generate_token(self):
        payload = {
            'user_id': self.id,
            'username': self.username,
            'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS']),
            'iat': datetime.utcnow()
        }
        token = pyjwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        self.token = token
        self.token_created_at = datetime.utcnow()
        db.session.commit()
        return token

    def verify_token(self):
        if not self.token or not self.token_created_at:
            return False

        try:
            payload = pyjwt.decode(self.token, app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
            if payload.get('user_id') != self.id:
                return False
            return True
        except pyjwt.ExpiredSignatureError:
            return False
        except pyjwt.InvalidTokenError:
            return False


# Модель Notes
class Notes(db.Model):
    __tablename__ = 'notes'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(200), nullable=True)
    content = db.Column(db.Text, nullable=False)
    date = db.Column(db.String(20), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('Users', backref=db.backref('user_notes', lazy=True))

    def __repr__(self):
        return f'<Notes {self.title}>'


# Декоратор для проверки авторизации
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get('user_id')
        if not user_id:
            flash('Пожалуйста, войдите в систему', 'warning')
            return redirect(url_for('login'))

        user = Users.query.get(user_id)
        if not user or not user.verify_token():
            session.clear()
            flash('Сессия истекла. Пожалуйста, войдите снова', 'warning')
            return redirect(url_for('login'))

        return f(*args, **kwargs)

    return decorated_function


# Функция для ручного добавления колонок
def upgrade_database():
    """Ручное обновление структуры БД"""
    db_path = 'instance/diary.db'

    # Проверяем существование БД
    if not os.path.exists(db_path):
        print("База данных не найдена, будет создана новая")
        return

    # Добавляем колонку user_id в таблицу notes
    try:
        if not column_exists('notes', 'user_id'):
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("ALTER TABLE notes ADD COLUMN user_id INTEGER REFERENCES users(id)")
            conn.commit()
            conn.close()
            print("✅ Колонка user_id добавлена в таблицу notes")
    except Exception as e:
        print(f"⚠️ Ошибка при добавлении user_id: {e}")

    # Добавляем колонки в таблицу users
    users_columns = ['token', 'token_created_at', 'created_at']
    for col in users_columns:
        try:
            if not column_exists('users', col):
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                if col == 'token':
                    cursor.execute("ALTER TABLE users ADD COLUMN token VARCHAR(500)")
                elif col == 'token_created_at':
                    cursor.execute("ALTER TABLE users ADD COLUMN token_created_at DATETIME")
                elif col == 'created_at':
                    cursor.execute("ALTER TABLE users ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP")
                conn.commit()
                conn.close()
                print(f"✅ Колонка {col} добавлена в таблицу users")
        except Exception as e:
            print(f"⚠️ Ошибка при добавлении {col}: {e}")


# Маршруты
@app.route('/')
def index():
    """Корневой маршрут - перенаправляет на home"""
    return redirect(url_for('home'))


@app.route('/home')
def home():
    """Стартовая страница - только регистрация и вход"""
    # Если пользователь уже авторизован - отправляем в блог
    if 'user_id' in session:
        user = Users.query.get(session['user_id'])
        if user and user.verify_token():
            return redirect(url_for('blog'))

    # Иначе показываем стартовую страницу с кнопками
    return render_template('home.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        # Валидация
        if not username or not email or not password:
            flash('Пожалуйста, заполните все поля', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Пароли не совпадают', 'danger')
            return render_template('register.html')

        if len(password) < 4:
            flash('Пароль должен содержать минимум 4 символа', 'danger')
            return render_template('register.html')

        # Проверка существующего пользователя
        existing_user = Users.query.filter_by(username=username).first()
        if existing_user:
            flash('Пользователь с таким именем уже существует', 'danger')
            return render_template('register.html')

        existing_email = Users.query.filter_by(email=email).first()
        if existing_email:
            flash('Пользователь с таким email уже существует', 'danger')
            return render_template('register.html')

        # Создание пользователя
        new_user = Users(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        # Генерация токена
        new_user.generate_token()

        # Создание сессии
        session['user_id'] = new_user.id
        session['username'] = new_user.username

        flash(f'Добро пожаловать, {username}!', 'success')
        return redirect(url_for('blog'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Пожалуйста, заполните все поля', 'danger')
            return render_template('login.html')

        user = Users.query.filter_by(username=username).first()

        if user and user.check_password(password):
            user.generate_token()
            session['user_id'] = user.id
            session['username'] = user.username
            flash(f'С возвращением, {username}!', 'success')
            return redirect(url_for('blog'))
        else:
            flash('Неверное имя пользователя или пароль', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    user_id = session.get('user_id')
    if user_id:
        user = Users.query.get(user_id)
        if user:
            user.token = None
            user.token_created_at = None
            db.session.commit()

    session.clear()
    flash('Вы успешно вышли из системы', 'info')
    return redirect(url_for('home'))


@app.route('/blog')
@login_required
def blog():
    """Главная страница блога (требует авторизации)"""

    # Получаем последнюю запись в дневнике для даты обновления
    last_note = Notes.query.filter_by(user_id=session['user_id']).order_by(Notes.date.desc()).first()

    if last_note:
        last_updated = last_note.date
        last_updated_source = "запись в дневнике"
    else:
        # Если нет записей, берем дату последнего достижения
        # Для примера - последнее достижение из списка
        last_updated = "Май 2025"
        last_updated_source = "достижение (авторизация)"

    # Данные для таблицы (7 дисциплин)
    disciplines = [
        {'name': 'Python основы', 'progress': '85%', 'homework': '90%',
         'comments': 'Уверенное владение синтаксисом, функциями, ООП'},
        {'name': 'Flask фреймворк', 'progress': '75%', 'homework': '80%',
         'comments': 'Создание маршрутов, шаблонов, работа с формами'},
        {'name': 'HTML/CSS', 'progress': '70%', 'homework': '65%', 'comments': 'В процессе изучения'},
        {'name': 'Базы данных (SQL)', 'progress': '60%', 'homework': '55%',
         'comments': 'Настроил SQLAlchemy, создал модели'},
        {'name': 'Git и GitHub', 'progress': '60%', 'homework': '55%', 'comments': 'Основные команды'},
        {'name': 'REST API', 'progress': '30%', 'homework': '25%', 'comments': 'Изучаю концепции'},
        {'name': 'Docker', 'progress': '20%', 'homework': '15%', 'comments': 'Планирую изучить'}
    ]

    user = Users.query.get(session['user_id'])
    return render_template('index.html',
                           disciplines=disciplines,
                           username=user.username,
                           last_updated=last_updated,
                           last_updated_source=last_updated_source)


@app.route('/notes')
@login_required
def notes():
    user_notes = Notes.query.filter_by(user_id=session['user_id']).order_by(Notes.date.desc()).all()
    return render_template('notes.html',
                           entries=user_notes,
                           today_date=datetime.now().strftime('%Y-%m-%d'))


@app.route('/add_note', methods=['POST'])
@login_required
def add_note():
    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    date = request.form.get('date', '').strip()
    subtitle = request.form.get('subtitle', '').strip()

    if not date:
        date = datetime.now().strftime('%Y-%m-%d')

    if title and content:
        new_note = Notes(
            title=title,
            subtitle=subtitle if subtitle else None,
            content=content,
            date=date,
            user_id=session['user_id']
        )
        db.session.add(new_note)
        db.session.commit()
        flash(f'✅ Запись "{title}" успешно добавлена!', 'success')
    else:
        flash('❌ Пожалуйста, заполните заголовок и текст записи!', 'danger')

    return redirect(url_for('notes'))


@app.route('/delete/<int:entry_id>')
@login_required
def delete_entry(entry_id):
    note = Notes.query.filter_by(id=entry_id, user_id=session['user_id']).first()

    if note:
        deleted_title = note.title
        db.session.delete(note)
        db.session.commit()
        flash(f'✅ Запись "{deleted_title}" удалена!', 'success')
    else:
        flash('❌ Запись не найдена!', 'danger')

    return redirect(url_for('notes'))


@app.route('/edit/<int:entry_id>', methods=['GET', 'POST'])
@login_required
def edit_entry(entry_id):
    note = Notes.query.filter_by(id=entry_id, user_id=session['user_id']).first()

    if not note:
        flash('Запись не найдена', 'danger')
        return redirect(url_for('notes'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subtitle = request.form.get('subtitle', '').strip()
        content = request.form.get('content', '').strip()
        date = request.form.get('date', '').strip()

        if title and content and date:
            note.title = title
            note.subtitle = subtitle if subtitle else None
            note.content = content
            note.date = date
            db.session.commit()
            flash('Запись успешно обновлена!', 'success')
            return redirect(url_for('notes'))

    return render_template('edit_note.html', entry=note, entry_id=entry_id)


if __name__ == '__main__':
    with app.app_context():
        # Создаем таблицы, если их нет
        db.create_all()
        # Обновляем структуру БД
        upgrade_database()
    app.run(debug=True)