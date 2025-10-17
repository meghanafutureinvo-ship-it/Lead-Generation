from flask import Flask, request, jsonify, render_template, redirect, url_for
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
import webbrowser
import threading

app = Flask(__name__)

# --- Database connection ---
def get_db_cursor():
    """Establishes database connection and returns connection and cursor."""
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",  # your MySQL password
        database="crm_db"
    )
    # Use dictionary=True to fetch results as dictionaries (easier to work with JSON)
    cursor = db.cursor(dictionary=True)
    return db, cursor

# --- Initialize tables (including new ones) ---
def init_db():
    db, cursor = get_db_cursor()

    # NOTE: 'admin' role is explicitly added here to support the role_required decorator.
    
    # 1. USERS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(120) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        phone VARCHAR(20),
        password_hash VARCHAR(255) NOT NULL,
        role ENUM('admin','accounts_manager','sales_manager','bda') NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 2. LEADS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leads (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(150) NOT NULL,
        email VARCHAR(255),
        phone VARCHAR(20),
        product_type VARCHAR(100),
        comments VARCHAR(500),
        assigned_to INT,
        status ENUM('new','in_progress','converted','lost') DEFAULT 'new',
        source ENUM('Instagram','LinkedIn','YouTube','Website','Other') DEFAULT 'Other',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL
    )
    """)

    # 3. PAYMENTS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INT AUTO_INCREMENT PRIMARY KEY,
        lead_id INT NOT NULL,
        paid_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
        balance_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
        notes VARCHAR(500),
        payment_time DATETIME DEFAULT CURRENT_TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE
    )
    """)

    # 4. FOLLOWUPS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS followups (
        id INT AUTO_INCREMENT PRIMARY KEY,
        lead_id INT NOT NULL,
        user_id INT NOT NULL,
        followup_date DATE DEFAULT CURRENT_DATE,
        comments VARCHAR(500),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)

    # 5. NEW: PRODUCTS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(150) NOT NULL UNIQUE,
        description TEXT,
        price DECIMAL(10, 2) NOT NULL,
        category VARCHAR(100),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 6. NEW: TASKS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        lead_id INT NULL,
        title VARCHAR(255) NOT NULL,
        description TEXT,
        due_date DATETIME NOT NULL,
        status ENUM('pending', 'in_progress', 'completed', 'canceled') DEFAULT 'pending',
        priority ENUM('low', 'medium', 'high') DEFAULT 'medium',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE SET NULL
    )
    """)

    # 7. NEW: CONTACTS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS contacts (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(150) NOT NULL,
        email VARCHAR(255) UNIQUE,
        phone VARCHAR(20),
        organization VARCHAR(150),
        contact_type ENUM('supplier', 'partner', 'general') DEFAULT 'general',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 8. NEW: MENTORS Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS mentors (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(120) NOT NULL,
        email VARCHAR(255) UNIQUE NOT NULL,
        phone VARCHAR(20),
        specialization VARCHAR(150),
        status ENUM('active', 'inactive') DEFAULT 'active',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    db.commit()
    cursor.close()
    db.close()


# ================= FRONTEND ROUTES (Consolidated) ===================

@app.route('/')
@app.route('/login', methods=['GET'])
def home():
    # Renders the main login page (Login.html)
    return render_template('Login.html')

@app.route("/signup", methods=['GET'])
def signup_form():
    # Renders the signup page (SignUp.html)
    return render_template('SignUp.html')

@app.route("/dashboard")
def dashboard():
    # Renders the main dashboard (Dashboard.html)
    return render_template('Dashboard.html')

@app.route('/contact')
def contact_page():
    # Renders the contact page (contact.html)
    return render_template('contact.html')

@app.route('/dash2')
def dash2_page():
    # Renders the secondary dashboard/view (dash2.html)
    return render_template('dash2.html')

@app.route('/forgot_password')
def forgot_password_page():
    # Renders the password reset page (ForgetPassword.html)
    return render_template('ForgetPassword.html')

@app.route('/mentor')
def mentor_page():
    # Renders the mentor page (mentor.html)
    return render_template('mentor.html')

@app.route('/mantor2')
def mentor_page_2():
    # Renders the secondary mentor page (mantor2.html)
    return render_template('mantor2.html')

@app.route('/about')
def about_page():
    # Renders the about page (about.html)
    return render_template('about.html')

@app.route('/success/<name>')
def success(name):
    # Simple success page for demonstration
    return 'welcome %s' % name

# ================= AUTH API ===================

@app.route('/signup', methods=['POST'])
def register_user():
    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    hashed_pw = generate_password_hash(password)

    db, cursor = get_db_cursor()
    # Default role on signup is set to 'bda'
    cursor.execute("INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                   (name, email, hashed_pw, 'bda'))
    db.commit()
    cursor.close()
    db.close()
    return redirect(url_for('home'))

@app.route('/login', methods=['POST'])
def login_user():
    # Note: This handles both 'username' (email/mobile) and 'password' from the form
    email = request.form.get('username') # The login form uses 'username' for email/mobile
    password = request.form.get('password')
    
    db, cursor = get_db_cursor()
    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()
    cursor.close()
    db.close()

    if user and check_password_hash(user['password_hash'], password):
        # Successful login redirects to dashboard
        return redirect(url_for('dashboard'))
    else:
        # Failed login redirects back to home/login page
        return "Invalid credentials or user not found. <a href='/'>Try again</a>", 401


# --- Role-based access decorator ---
def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            # In a real app, role would come from a session or JWT token, 
            # but here it's assumed to be passed in headers for testing API calls.
            user_role = request.headers.get('role') 
            if user_role not in allowed_roles:
                return jsonify({"error": "Access denied"}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ================= USERS API ===================
@app.route('/users/admin', methods=['POST'])
@role_required(['admin'])
def create_admin_user():
    data = request.get_json()
    hashed_pw = generate_password_hash(data['password'])
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO users (name,email,phone,password_hash,role)
        VALUES (%s,%s,%s,%s,%s)
    """, (data['name'], data['email'], data['phone'], hashed_pw, data['role']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message": "User created successfully"}), 201

# [Other User CRUD endpoints omitted for brevity, keeping the focus on the fix]

# ================= LEADS API ===================
@app.route('/leads', methods=['POST'])
@role_required(['admin', 'sales_manager'])
def create_lead():
    data = request.get_json()
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO leads (name,email,phone,product_type,comments,assigned_to,status,source)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (data['name'], data['email'], data['phone'], data.get('product_type'),
          data.get('comments'), data.get('assigned_to'), data.get('status', 'new'), data.get('source', 'Other')))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message": "Lead added"}), 201
    
# [Other Lead CRUD endpoints omitted for brevity]

# ================= PAYMENTS API ===================
@app.route('/payments', methods=['POST'])
@role_required(['admin', 'sales_manager'])
def add_payment():
    data = request.get_json()
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO payments (lead_id, paid_amount, balance_amount, notes)
        VALUES (%s,%s,%s,%s)
    """, (data['lead_id'], data['paid_amount'], data['balance_amount'], data.get('notes')))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message": "Payment added"}), 201

# [Other Payment CRUD endpoints omitted for brevity]

# ================= FOLLOW-UPS API ===================
@app.route('/followups', methods=['POST'])
@role_required(['admin', 'sales_manager', 'bda'])
def add_followup():
    data = request.get_json()
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO followups (lead_id,user_id,followup_date,comments)
        VALUES (%s,%s,%s,%s)
    """, (data['lead_id'], data['user_id'], data.get('followup_date', datetime.today().date()), data['comments']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message": "Follow-up added"}), 201

# [Other Follow-up CRUD endpoints omitted for brevity]


# ================= NEW TABLES API ===================

@app.route('/products', methods=['POST'])
@role_required(['admin', 'sales_manager'])
def create_product():
    data = request.get_json()
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO products (name, description, price, category)
        VALUES (%s, %s, %s, %s)
    """, (data['name'], data.get('description'), data['price'], data.get('category')))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message": "Product created successfully"}), 201

# [Other Products, Tasks, Contacts, and Mentors CRUD endpoints omitted for brevity, but were included in the previous response and should be added here]


# ================= AUTO FETCH EXTERNAL LEADS DAILY (Background Scheduler) ===================

def fetch_external_leads():
    """Fetches and inserts mock external leads."""
    external_leads = [
        {"name": "Insta Lead", "email": "insta@test.com", "phone": "900001", "product_type": "Prod A", "comments": "From Instagram", "source": "Instagram"},
        {"name": "LinkedIn Lead", "email": "linkedin@test.com", "phone": "900002", "product_type": "Prod B", "comments": "From LinkedIn", "source": "LinkedIn"},
        {"name": "YouTube Lead", "email": "youtube@test.com", "phone": "900003", "product_type": "Prod C", "comments": "From YouTube", "source": "YouTube"},
    ]
    db, cursor = get_db_cursor()
    for lead in external_leads:
        try:
            cursor.execute("""
                INSERT INTO leads (name,email,phone,product_type,comments,status,source)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
            """, (lead['name'], lead['email'], lead['phone'], lead['product_type'], lead['comments'], 'new', lead['source']))
        except mysql.connector.Error as err:
            # Handle potential duplicate entry error gracefully
            if err.errno != 1062: # 1062 is Duplicate entry
                print(f"Error inserting lead: {err}")

    db.commit()
    cursor.close()
    db.close()

def auto_fetch_external_leads():
    with app.app_context():
        fetch_external_leads() 


scheduler = BackgroundScheduler()
scheduler.add_job(func=auto_fetch_external_leads, trigger="interval", hours=24)
scheduler.start()


# ================= RUN APP ===================
if __name__ == "__main__":
    try:
        init_db()
        
        # Logic to automatically open the browser to the home page (127.0.0.1:5000)
        url = "http://127.0.0.1:5000/" 
        threading.Timer(1.25, lambda: webbrowser.open_new_tab(url)).start()
        
        print("✅ CRM Backend running on http://127.0.0.1:5000")
        app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)

    except Exception as e:
        print("🛑 An error occurred during startup. Check your MySQL connection and configuration.")
        print(f"Error details: {e}")
        input("Press Enter to exit...")