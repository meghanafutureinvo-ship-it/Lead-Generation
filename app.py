from flask import Flask, request, jsonify
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler

app = Flask(__name__)

# --- Database connection ---
def get_db_cursor():
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",       # your MySQL password
        database="crm_db"
    )
    cursor = db.cursor(dictionary=True)
    return db, cursor

# --- Role-based access decorator ---
def role_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user_role = request.headers.get('role')
            if user_role not in allowed_roles:
                return jsonify({"error": "Access denied"}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator

# --- Initialize tables ---
def init_db():
    db, cursor = get_db_cursor()
    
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
    
    db.commit()
    cursor.close()
    db.close()

# ================= USERS ===================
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
    return jsonify({"message":"Admin user created successfully"}), 201

@app.route('/users', methods=['POST'])
@role_required(['admin'])
def create_user():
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
    return jsonify({"message":"User created successfully"}), 201

@app.route('/users', methods=['GET'])
@role_required(['admin'])
def get_users():
    db, cursor = get_db_cursor()
    cursor.execute("SELECT id,name,email,phone,role,created_at FROM users")
    users = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(users)

# ================= LEADS ===================
@app.route('/leads', methods=['POST'])
@role_required(['admin','sales_manager'])
def create_lead():
    data = request.get_json()
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO leads (name,email,phone,product_type,comments,assigned_to,status,source)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """,(data['name'], data['email'], data['phone'], data.get('product_type'),
         data.get('comments'), data.get('assigned_to'), data.get('status','new'), data.get('source','Other')))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message":"Lead added"}), 201

@app.route('/leads', methods=['GET'])
def get_leads():
    role = request.headers.get('role')
    db, cursor = get_db_cursor()
    if role == 'bda':
        cursor.execute("SELECT id,name,email,phone,product_type,comments,source FROM leads")
    else:
        cursor.execute("""
            SELECT leads.*, users.name AS assigned_to_name
            FROM leads
            LEFT JOIN users ON leads.assigned_to=users.id
        """)
    leads = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(leads)

# ================= EXTERNAL LEADS ===================
@app.route('/external_leads/fetch', methods=['POST'])
@role_required(['admin','sales_manager'])
def fetch_external_leads():
    external_leads = [
        {"name":"Insta Lead","email":"insta@test.com","phone":"900001","product_type":"Prod A","comments":"From Instagram","source":"Instagram"},
        {"name":"LinkedIn Lead","email":"linkedin@test.com","phone":"900002","product_type":"Prod B","comments":"From LinkedIn","source":"LinkedIn"},
        {"name":"YouTube Lead","email":"youtube@test.com","phone":"900003","product_type":"Prod C","comments":"From YouTube","source":"YouTube"},
    ]
    db, cursor = get_db_cursor()
    for lead in external_leads:
        cursor.execute("""
            INSERT INTO leads (name,email,phone,product_type,comments,status,source)
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        """,(lead['name'],lead['email'],lead['phone'],lead['product_type'],lead['comments'],'new',lead['source']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message":"External leads imported","count":len(external_leads)}),201

# ================= PAYMENTS ===================
@app.route('/payments', methods=['POST'])
@role_required(['admin','sales_manager'])
def add_payment():
    data = request.get_json()
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO payments (lead_id, paid_amount, balance_amount, notes)
        VALUES (%s,%s,%s,%s)
    """,(data['lead_id'], data['paid_amount'], data['balance_amount'], data.get('notes')))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message":"Payment added"}),201

@app.route('/payments', methods=['GET'])
def get_payments():
    role = request.headers.get('role')
    db, cursor = get_db_cursor()
    if role=='accounts_manager':
        cursor.execute("SELECT SUM(paid_amount) AS total_paid, SUM(balance_amount) AS total_balance FROM payments")
    else:
        cursor.execute("""
            SELECT payments.*, leads.name AS lead_name
            FROM payments
            JOIN leads ON payments.lead_id=leads.id
        """)
    payments = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(payments)

# ================= FOLLOW-UPS ===================
@app.route('/followups', methods=['POST'])
@role_required(['admin','sales_manager','bda'])
def add_followup():
    data = request.get_json()
    db, cursor = get_db_cursor()
    cursor.execute("""
        INSERT INTO followups (lead_id,user_id,followup_date,comments)
        VALUES (%s,%s,%s,%s)
    """,(data['lead_id'],data['user_id'],data.get('followup_date',datetime.today().date()),data['comments']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"message":"Follow-up added"}),201

@app.route('/followups', methods=['GET'])
def get_followups():
    role = request.headers.get('role')
    db, cursor = get_db_cursor()
    if role=='bda':
        cursor.execute("SELECT lead_id,comments,followup_date FROM followups")
    else:
        cursor.execute("""
            SELECT followups.*, users.name AS user_name, leads.name AS lead_name
            FROM followups
            JOIN users ON followups.user_id=users.id
            JOIN leads ON followups.lead_id=leads.id
        """)
    followups = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(followups)

# ================= AUTO FETCH EXTERNAL LEADS DAILY ===================
def auto_fetch_external_leads():
    with app.app_context():
        fetch_external_leads()

scheduler = BackgroundScheduler()
scheduler.add_job(func=auto_fetch_external_leads, trigger="interval", hours=24)
scheduler.start()

# ================= RUN APP ===================
if __name__=="__main__":
    init_db()
    print("✅ CRM Backend running on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
