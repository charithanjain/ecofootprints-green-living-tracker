import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
import pymysql
from flask import jsonify
from werkzeug.utils import secure_filename
import pymysql.cursors
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your_secret_key'
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

def get_db_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='',
        db='greenliving',
        cursorclass=pymysql.cursors.DictCursor
    )

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('posts'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
            user = cursor.fetchone()
            if user:
                session['user_id'] = user['id']
                session['username'] = user['username']
                return redirect(url_for('posts'))
            else:
                error = 'Invalid credentials'
                flash(error)
        conn.close()
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", (username, email, password))
            conn.commit()
        conn.close()
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/posts')
def posts():
    if 'username' not in session:
        return redirect(url_for('login'))
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            sql = """
                SELECT posts.id, posts.image_url, posts.likes, posts.user_id, users.username, posts.caption
                FROM posts
                JOIN users ON posts.user_id = users.id
                ORDER BY posts.id DESC
            """
            cursor.execute(sql)
            posts = cursor.fetchall()
    finally:
        connection.close()
    return render_template('posts.html', posts=posts)
    
@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/help')
def help():
    return render_template('help.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            # Use forward slashes for the file path
            image_url = os.path.join('uploads', filename).replace('\\', '/')
            category = request.form.get('category')
            user_id = session['user_id']
            conn = get_db_connection()
            with conn.cursor() as cursor:
                cursor.execute("INSERT INTO posts (user_id, image_url, caption) VALUES (%s, %s, %s)", (user_id, image_url, category))
                conn.commit()
            conn.close()
            return redirect(url_for('posts'))
    return redirect(url_for('posts'))



@app.route('/like/<int:post_id>', methods=['POST'])
def like(post_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user_id = session['user_id']
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM likes WHERE user_id=%s AND post_id=%s", (user_id, post_id))
        like = cursor.fetchone()
        if not like:
            cursor.execute("INSERT INTO likes (user_id, post_id) VALUES (%s, %s)", (user_id, post_id))
            cursor.execute("UPDATE posts SET likes = likes + 1 WHERE id = %s", (post_id,))
        conn.commit()
    conn.close()
    return redirect(url_for('posts'))

@app.route('/scoreboard')
def scoreboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT posts.id, posts.image_url, posts.likes, posts.caption, users.username 
            FROM posts 
            JOIN users ON posts.user_id = users.id 
            WHERE posts.likes > 0
            ORDER BY posts.likes DESC 
            LIMIT 10
        """)
        scoreboard = cursor.fetchall()
    conn.close()
    
    # Assigning crowns based on tied scores
    if scoreboard:
        current_likes = scoreboard[0]['likes']
        crown_count = 0
        for post in scoreboard:
            if post['likes'] < current_likes:
                crown_count += 1
                current_likes = post['likes']
            if crown_count == 0:
                post['crown'] = 'gold'
            elif crown_count == 1:
                post['crown'] = 'silver'
            elif crown_count == 2:
                post['crown'] = 'bronze'
            else:
                post['crown'] = 'normal'
    
    return render_template('scoreboard.html', scoreboard=scoreboard)


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    return redirect(url_for('login'))


@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            sql = "SELECT * FROM users WHERE username=%s"
            cursor.execute(sql, (session['username'],))
            user = cursor.fetchone()
            sql = "SELECT COUNT(*) as total_posts FROM posts WHERE user_id=%s"
            cursor.execute(sql, (user['id'],))
            total_posts = cursor.fetchone()['total_posts']
            sql = "SELECT * FROM posts WHERE user_id=%s"
            cursor.execute(sql, (user['id'],))
            posts = cursor.fetchall()
            for post in posts:
                post['is_liked'] = False
                sql = "SELECT * FROM likes WHERE user_id=%s AND post_id=%s"
                cursor.execute(sql, (user['id'], post['id']))
                if cursor.fetchone():
                    post['is_liked'] = True
    finally:
        connection.close()
    return render_template('profile.html', user=user, total_posts=total_posts, posts=posts)

if __name__ == '__main__':
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    app.run(debug=True)
