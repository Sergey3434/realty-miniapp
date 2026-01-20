import os
import sqlite3
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), 'realty.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            price TEXT NOT NULL,
            category TEXT NOT NULL,
            image_url TEXT NOT NULL
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER NOT NULL,
            property_id INTEGER NOT NULL,
            UNIQUE(user_id, property_id)
        )
    ''')
    # Добавляем примеры, если таблица пуста
    cur.execute("SELECT COUNT(*) FROM properties")
    if cur.fetchone()[0] == 0:
        sample_data = [
            ("2-комн. квартира, центр", "9 200 000 ₽", "Квартиры", "https://via.placeholder.com/300x140/e0e0e0/000000?text=Квартира"),
            ("3-комн. квартира, новостройка", "11 500 000 ₽", "Квартиры", "https://via.placeholder.com/300x140/e0e0e0/000000?text=Новостройка"),
            ("Дом 150 м², участок 10 соток", "18 000 000 ₽", "Дома", "https://via.placeholder.com/300x140/e0e0e0/000000?text=Дом"),
            ("Офис 80 м², бизнес-центр", "1 800 000 ₽/мес", "Коммерция", "https://via.placeholder.com/300x140/e0e0e0/000000?text=Офис"),
            ("Участок ИЖС, 15 соток", "3 500 000 ₽", "Участки", "https://via.placeholder.com/300x140/e0e0e0/000000?text=Участок")
        ]
        cur.executemany(
            "INSERT INTO properties (title, price, category, image_url) VALUES (?, ?, ?, ?)",
            sample_data
        )
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/properties')
def get_properties():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM properties ORDER BY id")
    props = [dict(row) for row in cur.fetchall()]
    conn.close()
    return jsonify(props)

@app.route('/api/favorites', methods=['POST'])
def toggle_favorite():
    data = request.json
    user_id = data.get('user_id')
    prop_id = data.get('property_id')
    if not user_id or not prop_id:
        return jsonify({"error": "user_id and property_id required"}), 400

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM favorites WHERE user_id = ? AND property_id = ?", (user_id, prop_id))
    exists = cur.fetchone()
    if exists:
        cur.execute("DELETE FROM favorites WHERE user_id = ? AND property_id = ?", (user_id, prop_id))
        action = "removed"
    else:
        cur.execute("INSERT OR IGNORE INTO favorites (user_id, property_id) VALUES (?, ?)", (user_id, prop_id))
        action = "added"
    conn.commit()
    conn.close()
    return jsonify({"status": "ok", "action": action})

@app.route('/api/favorites/<int:user_id>')
def get_favorites(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
        SELECT p.* FROM properties p
        JOIN favorites f ON p.id = f.property_id
        WHERE f.user_id = ?
    """, (user_id,))
    favs = [dict(row) for row in cur.fetchall()]
    conn.close()
    return jsonify(favs)

if __name__ == '__main__':
    init_db()  # создаёт БД при первом запуске
    app.run(debug=True, port=5000)