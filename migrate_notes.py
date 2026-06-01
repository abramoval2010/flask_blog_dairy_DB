# migrate_notes.py
import json
import os
import sqlite3
from datetime import datetime

# Путь к старому JSON файлу
json_path = 'diary_entries.json'
db_path = 'instance/diary.db'

# Проверяем, есть ли старый JSON файл
if os.path.exists(json_path):
    print("Найден старый JSON файл с записями...")

    # Загружаем записи из JSON
    with open(json_path, 'r', encoding='utf-8') as f:
        old_entries = json.load(f)

    if old_entries:
        print(f"Найдено {len(old_entries)} записей для переноса")

        # Подключаемся к БД
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Проверяем, есть ли записи в БД
        cursor.execute("SELECT COUNT(*) FROM notes")
        count = cursor.fetchone()[0]

        if count == 0:
            # Переносим записи
            for note_id, note_data in old_entries.items():
                cursor.execute("""
                    INSERT INTO notes (title, subtitle, content, date, created_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    note_data.get('title', 'Без названия'),
                    note_data.get('subtitle', ''),
                    note_data.get('content', ''),
                    note_data.get('date', datetime.now().strftime('%Y-%m-%d')),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ))
            conn.commit()
            print(f"✅ Перенесено {len(old_entries)} записей в базу данных")
        else:
            print(f"В БД уже есть {count} записей, перенос не требуется")

        conn.close()
    else:
        print("JSON файл пуст")
else:
    print("Старый JSON файл не найден")