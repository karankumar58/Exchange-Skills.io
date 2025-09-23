from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import traceback

app = Flask(__name__)
app.config['SECRET_KEY'] = 'debug_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///simple_debug.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

@app.route('/')
def index():
    return '''
    <h1>Simple Debug App</h1>
    <p>Current session: {}</p>
    <a href="/login">Login</a> | <a href="/dashboard">Dashboard</a> | <a href="/users">View Users</a>
    '''.format(dict(session))

@app.route('/login', methods=['GET', 'POST'])
def login():
    print("\n" + "="*50)
    print("LOGIN ROUTE CALLED")
    print(f"Method: {request.method}")
    print(f"Current session: {dict(session)}")
    
    if request.method == 'POST':
        try:
            print("POST REQUEST RECEIVED")
            
            # Get form data
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            
            print(f"Username: '{username}'")
            print(f"Password: '{password}'")
            print(f"Form data: {dict(request.form)}")
            
            # Basic validation
            if not username or not password:
                print("ERROR: Missing username or password")
                flash('Username and password required', 'danger')
                return render_template('simple_login.html')
            
            if len(username) < 3:
                print("ERROR: Username too short")
                flash('Username must be at least 3 characters', 'danger')
                return render_template('simple_login.html')
            
            if len(password) < 4:
                print("ERROR: Password too short")
                flash('Password must be at least 4 characters', 'danger')
                return render_template('simple_login.html')
            
            print("Validation passed, checking database...")
            
            # Check if user exists
            user = User.query.filter_by(username=username).first()
            print(f"User found in database: {user is not None}")
            
            if user:
                print("User exists, checking password...")
                if check_password_hash(user.password, password):
                    print("Password correct, setting session...")
                    session['user_id'] = user.id
                    session['username'] = user.username
                    print(f"Session set: {dict(session)}")
                    flash(f'Welcome back, {username}!', 'success')
                    print("Redirecting to dashboard...")
                    return redirect(url_for('dashboard'))
                else:
                    print("Password incorrect")
                    flash('Wrong password', 'danger')
                    return render_template('simple_login.html')
            else:
                print("User doesn't exist, creating new user...")
                
                # Create new user
                email = f"{username}@test.com"
                hashed_password = generate_password_hash(password)
                
                new_user = User(
                    username=username,
                    email=email,
                    password=hashed_password
                )
                
                print("Adding user to database...")
                db.session.add(new_user)
                db.session.commit()
                print(f"User created with ID: {new_user.id}")
                
                # Set session
                session['user_id'] = new_user.id
                session['username'] = new_user.username
                print(f"Session set for new user: {dict(session)}")
                
                flash(f'Welcome {username}! Account created.', 'success')
                print("Redirecting to dashboard...")
                return redirect(url_for('dashboard'))
                
        except Exception as e:
            print(f"EXCEPTION in login: {str(e)}")
            print(f"Traceback: {traceback.format_exc()}")
            flash(f'Error: {str(e)}', 'danger')
            return render_template('simple_login.html')
    
    print("Rendering login template...")
    return render_template('simple_login.html')

@app.route('/dashboard')
def dashboard():
    print("\n" + "="*50)
    print("DASHBOARD ROUTE CALLED")
    print(f"Session: {dict(session)}")
    
    if 'user_id' not in session:
        print("No user_id in session, redirecting to login")
        flash('Please login first', 'warning')
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    if not user:
        print("User not found in database")
        session.clear()
        flash('User not found', 'danger')
        return redirect(url_for('login'))
    
    print(f"Dashboard loaded for user: {user.username}")
    return f'''
    <h1>Dashboard</h1>
    <h2>Welcome, {user.username}!</h2>
    <p>User ID: {user.id}</p>
    <p>Email: {user.email}</p>
    <p>Session: {dict(session)}</p>
    <a href="/logout">Logout</a> | <a href="/">Home</a>
    '''

@app.route('/logout')
def logout():
    print("LOGOUT CALLED")
    session.clear()
    flash('Logged out', 'info')
    return redirect(url_for('index'))

@app.route('/users')
def users():
    all_users = User.query.all()
    html = '<h1>All Users</h1>'
    html += f'<p>Total: {len(all_users)}</p>'
    for user in all_users:
        html += f'<p>ID: {user.id}, Username: {user.username}, Email: {user.email}</p>'
    html += '<br><a href="/">Home</a>'
    return html

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Database created!")
    
    print("Starting simple debug app on port 5004...")
    app.run(debug=True, port=5004)
