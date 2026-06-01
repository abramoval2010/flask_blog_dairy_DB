# add_initial_notes.py
from app import app, db, Notes
from datetime import datetime

with app.app_context():
    # Добавляем записи для пользователя с ID=1 (Александр)
    initial_notes = [
        {
            'title': 'Первый день изучения Flask',
            'subtitle': 'Начало пути',
            'content': 'Сегодня я начал изучать Flask фреймворк. Узнал про маршруты и шаблоны. Создал свое первое приложение!',
            'date': '2025-01-15'
        },
        {
            'title': 'Освоил HTML/CSS',
            'subtitle': 'Верстка',
            'content': 'Научился верстать адаптивные страницы. Теперь понимаю flexbox и grid. CSS стал моим любимым инструментом.',
            'date': '2025-02-10'
        },
        {
            'title': 'Работа с формами',
            'subtitle': 'Flask-WTF',
            'content': 'Разобрался как обрабатывать POST запросы в Flask. Теперь могу создавать формы и сохранять данные.',
            'date': '2025-03-05'
        },
        {
            'title': 'Подключил базу данных',
            'subtitle': 'SQLite и SQLAlchemy',
            'content': 'Научился работать с базами данных. Создал модели, научился сохранять и получать данные.',
            'date': '2025-04-01'
        },
        {
            'title': 'Сделал авторизацию',
            'subtitle': 'JWT токены',
            'content': 'Реализовал регистрацию и вход пользователей. Теперь дневник доступен только авторизованным пользователям.',
            'date': '2025-05-20'
        }
    ]

    count = 0
    for note_data in initial_notes:
        new_note = Notes(
            title=note_data['title'],
            subtitle=note_data['subtitle'],
            content=note_data['content'],
            date=note_data['date'],
            user_id=1  # ID пользователя Александр
        )
        db.session.add(new_note)
        count += 1

    db.session.commit()
    print(f"✅ Добавлено {count} записей для пользователя Александр")

    # Проверяем
    from app import Notes

    notes = Notes.query.filter_by(user_id=1).all()
    print(f"\n📝 Теперь у пользователя Александр {len(notes)} записей:")
    for note in notes:
        print(f"  - {note.title} ({note.date})")