import sqlite3
import os
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

conn = sqlite3.connect("chat.db", check_same_thread=False)
c = conn.cursor()
c.execute("""CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room TEXT, name TEXT, avatar TEXT, text TEXT, audio TEXT, image TEXT, time TEXT
)""")
conn.commit()

online_users = {}

@app.route("/")
def index():
    return render_template("index.html")

@socketio.on("join")
def handle_join(data):
    name = data.get("name")
    room = data.get("room", "general")
    join_room(room)
    online_users[request.sid] = name
    c.execute("SELECT name, avatar, text, audio, image, time FROM messages WHERE room=? ORDER BY id", (room,))
    for row in c.fetchall():
        emit("message", {
            "name": row[0], "avatar": row[1], "text": row[2],
            "audio": row[3], "image": row[4], "time": row[5]
        })
    emit("online", len(online_users), to=room)

@socketio.on("message")
def handle_message(data):
    room = data.get("room", "general")
    c.execute(
        "INSERT INTO messages (room, name, avatar, text, audio, image, time) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (room, data.get("name"), data.get("avatar"), data.get("text"),
         data.get("audio"), data.get("image"), data.get("time"))
    )
    conn.commit()
    emit("message", data, to=room)

@socketio.on("typing")
def handle_typing(data):
    room = data.get("room", "general")
    emit("typing", data.get("name"), to=room, include_self=False)

@socketio.on("disconnect")
def handle_disconnect():
    online_users.pop(request.sid, None)
    emit("online", len(online_users), broadcast=True)

if __name__ == "__main__":
    socketio.run(app, port=int(os.environ.get("PORT", 5000)))