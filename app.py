from flask import Flask, render_template, request, redirect, session, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
import MySQLdb

app = Flask(__name__)
app.secret_key = "supersecretkey"
socketio = SocketIO(app, cors_allowed_origins="*")

# Database connection
def get_db():
    return MySQLdb.connect(host="localhost", user="root", passwd="root", db="instant_chat")

# Track online users: username -> sid
online_users = {}

@app.route('/')
def home():
    if "user" in session:
        return redirect("/chat")
    return redirect("/login")

@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username").strip()
        phone = request.form.get("phone").strip()
        password = request.form.get("password").strip()

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE phone=%s OR username=%s", (phone, username))
        if cursor.fetchone():
            conn.close()
            return "Phone or username already registered"

        cursor.execute("INSERT INTO users (username, phone, password) VALUES (%s, %s, %s)",
                       (username, phone, password))
        conn.commit()
        conn.close()
        return redirect("/login")
    return render_template("register.html")

@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form.get("phone").strip()
        password = request.form.get("password").strip()

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT username FROM users WHERE phone=%s AND password=%s", (phone, password))
        user = cursor.fetchone()
        if user:
            username = user[0]
            session["user"] = username

            cursor.execute("UPDATE users SET online=TRUE WHERE username=%s", (username,))
            conn.commit()
            conn.close()
            return redirect("/chat")
        conn.close()
        return "Invalid phone or password"
    return render_template("login.html")

@app.route('/logout')
def logout():
    if "user" in session:
        username = session["user"]
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET online=FALSE WHERE username=%s", (username,))
        conn.commit()
        conn.close()
        session.pop("user")
    return redirect("/login")

@app.route('/chat')
def chat():
    if "user" not in session:
        return redirect("/login")

    username = session["user"]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT username, online FROM users WHERE username != %s", (username,))
    users = cursor.fetchall()
    conn.close()

    return render_template("chat.html", username=username, users=users)

@app.route('/search', methods=["POST"])
def search():
    if "user" not in session:
        return jsonify([])

    query = request.json.get("query", "")
    username = session["user"]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT username, online FROM users WHERE username LIKE %s AND username != %s",
                   ('%' + query + '%', username))
    users = cursor.fetchall()
    conn.close()
    return jsonify(users)

# Socket.IO Events

@socketio.on('connect')
def handle_connect():
    user = session.get('user')
    if user:
        online_users[user] = request.sid
        print(f"{user} connected")

@socketio.on('disconnect')
def handle_disconnect():
    sid = request.sid
    user = None
    for username, user_sid in online_users.items():
        if user_sid == sid:
            user = username
            break
    if user:
        # Remove from online_users dict
        online_users.pop(user)

        # Update DB online status to False
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET online=FALSE WHERE username=%s", (user,))
        conn.commit()
        conn.close()

        print(f"{user} disconnected and marked offline")

@socketio.on('join')
def on_join(data):
    username = data.get('username')
    if username:
        online_users[username] = request.sid
        join_room(username)

@socketio.on('typing')
def on_typing(data):
    to_user = data.get('to')
    from_user = data.get('from')
    if to_user in online_users:
        emit('typing', {'from': from_user}, room=online_users[to_user])

@socketio.on('send_message')
def handle_send_message(data):
    sender = data.get('from')
    recipient = data.get('to')
    message = data.get('message')
    if not sender or not recipient or not message:
        return

    # Send message to recipient
    if recipient in online_users:
        emit('receive_message', {
            'from': sender,
            'message': message
        }, room=online_users[recipient])

    # Echo back to sender
    emit('receive_message', {
        'from': sender,
        'message': message
    }, room=request.sid)

if __name__ == "__main__":
    socketio.run(app, host='0.0.0.0',  debug=True)