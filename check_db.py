# check_db.py
from app import app, db, Users, Notes

with app.app_context():
    print("=" * 50)
    print("ПРОВЕРКА БАЗЫ ДАННЫХ")
    print("=" * 50)

    # Проверяем пользователей
    users = Users.query.all()
    print(f"\n👥 Пользователи ({len(users)}):")
    for user in users:
        print(f"  - ID: {user.id}, Имя: {user.username}, Email: {user.email}")

    # Проверяем записи
    notes = Notes.query.all()
    print(f"\n📝 Записи в дневнике ({len(notes)}):")
    for note in notes:
        user_name = Users.query.get(note.user_id).username if note.user_id else "Нет пользователя"
        print(f"  - ID: {note.id}, Заголовок: {note.title}, Пользователь: {user_name}, Дата: {note.date}")

    # Проверяем записи для текущего пользователя (если есть)
    if users:
        current_user = users[0]
        user_notes = Notes.query.filter_by(user_id=current_user.id).all()
        print(f"\n📝 Записи пользователя '{current_user.username}' ({len(user_notes)}):")
        for note in user_notes:
            print(f"  - {note.title}: {note.content[:50]}...")