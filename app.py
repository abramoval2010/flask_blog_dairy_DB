from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from datetime import datetime
import os

app = Flask(__name__)

# Конфигурация базы данных
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///diary.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Инициализация базы данных
db = SQLAlchemy(app)
migrate = Migrate(app, db)


# Модель Notes (создана с учетом будущего добавления subtitle)
class Notes(db.Model):
    __tablename__ = 'notes'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(200), nullable=True)  # Будет добавлено позже
    content = db.Column(db.Text, nullable=False)
    date = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Notes {self.title}>'

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'subtitle': self.subtitle,
            'content': self.content,
            'date': self.date
        }


@app.route('/')
def blog():
    # Данные для таблицы (7 дисциплин)
    disciplines = [
        {
            'name': 'Python основы',
            'progress': '85%',
            'homework': '90%',
            'comments': 'Уверенное владение синтаксисом, функциями, ООП'
        },
        {
            'name': 'Flask фреймворк',
            'progress': '75%',
            'homework': '80%',
            'comments': 'Создание маршрутов, шаблонов, работа с формами'
        },
        {
            'name': 'HTML/CSS',
            'progress': '70%',
            'homework': '65%',
            'comments': 'В процессе изучения'
        },
        {
            'name': 'Базы данных (SQL)',
            'progress': '50%',
            'homework': '45%',
            'comments': 'Базовые запросы, JOIN'
        },
        {
            'name': 'Git и GitHub',
            'progress': '60%',
            'homework': '55%',
            'comments': 'Основные команды'
        },
        {
            'name': 'REST API',
            'progress': '30%',
            'homework': '25%',
            'comments': 'Изучаю концепции'
        },
        {
            'name': 'Docker',
            'progress': '20%',
            'homework': '15%',
            'comments': 'Планирую изучить'
        }
    ]

    return render_template('index.html', disciplines=disciplines)


@app.route('/notes', methods=['GET', 'POST'])
def notes():
    message = None

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        date = request.form.get('date', '').strip()
        subtitle = request.form.get('subtitle', '').strip()  # Новое поле

        # Если дата не указана, ставим сегодняшнюю
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')

        if title and content:
            # Проверяем, нет ли уже записи с таким заголовком
            existing_note = Notes.query.filter_by(title=title).first()

            if not existing_note:
                # Создаем новую запись в БД
                new_note = Notes(
                    title=title,
                    subtitle=subtitle if subtitle else None,
                    content=content,
                    date=date
                )
                db.session.add(new_note)
                db.session.commit()
                message = f"✅ Запись '{title}' успешно добавлена!"
            else:
                message = f"⚠️ Запись с заголовком '{title}' уже существует!"
        else:
            message = "❌ Пожалуйста, заполните заголовок и текст записи!"

    # Получаем все записи из БД и сортируем по дате (от новых к старым)
    all_notes = Notes.query.order_by(Notes.date.desc()).all()

    return render_template('notes.html',
                           entries=all_notes,
                           message=message,
                           today_date=datetime.now().strftime('%Y-%m-%d'))


@app.route('/delete/<int:entry_id>')
def delete_entry(entry_id):
    note = Notes.query.get(entry_id)

    if note:
        deleted_title = note.title
        db.session.delete(note)
        db.session.commit()
        message = f"✅ Запись '{deleted_title}' удалена!"
    else:
        message = "❌ Запись не найдена!"

    return redirect(url_for('notes'))


@app.route('/edit/<int:entry_id>', methods=['GET', 'POST'])
def edit_entry(entry_id):
    note = Notes.query.get(entry_id)

    if not note:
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
            return redirect(url_for('notes'))

    return render_template('edit_note.html', entry=note, entry_id=entry_id)


@app.route('/notes/stats')
def notes_stats():
    total_entries = Notes.query.count()

    if total_entries > 0:
        # Самая новая запись
        newest = Notes.query.order_by(Notes.date.desc()).first()
        # Самая старая запись
        oldest = Notes.query.order_by(Notes.date.asc()).first()
    else:
        newest = None
        oldest = None

    return render_template('notes_stats.html',
                           total=total_entries,
                           newest=newest.to_dict() if newest else None,
                           oldest=oldest.to_dict() if oldest else None)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Создаем таблицы, если их нет
    app.run(debug=True)