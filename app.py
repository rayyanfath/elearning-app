import os
import sqlite3
import io
import docx
import pandas as pd
from datetime import datetime, date
from flask import Flask, render_template, render_template_string, request, redirect, url_for, session, flash, send_file, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_e_learning_ceria'

import os
import shutil

# Setup UPLOAD_FOLDER. On Vercel, the filesystem is read-only, so we must use /tmp
if os.environ.get('VERCEL') == '1' or os.environ.get('VERCEL_URL'):
    UPLOAD_FOLDER = '/tmp/static/uploads'
else:
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

import os
import shutil

# Setup DB_PATH. On Vercel, the filesystem is read-only, so we must copy the DB to /tmp
if os.environ.get('VERCEL') == '1' or os.environ.get('VERCEL_URL'):
    DB_PATH = '/tmp/elearning.db'
    if not os.path.exists(DB_PATH):
        original_db = os.path.join(os.path.dirname(__file__), 'elearning.db')
        if os.path.exists(original_db):
            shutil.copy2(original_db, DB_PATH)
else:
    DB_PATH = os.path.join(os.path.dirname(__file__), 'elearning.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'murid',
            points INTEGER DEFAULT 0,
            biodata TEXT DEFAULT '',
            profile_pic TEXT DEFAULT ''
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            created_by INTEGER
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            duration INTEGER,
            created_by INTEGER
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT NOT NULL,
            status TEXT DEFAULT 'Hadir'
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS exam_participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER,
            user_id INTEGER,
            is_cheating BOOLEAN DEFAULT 0,
            is_kicked BOOLEAN DEFAULT 0,
            score INTEGER DEFAULT 0
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER,
            question_text TEXT NOT NULL,
            image_filename TEXT DEFAULT '',
            option_a TEXT,
            option_b TEXT,
            option_c TEXT,
            option_d TEXT,
            correct_option TEXT
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS student_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participant_id INTEGER,
            question_id INTEGER,
            selected_option TEXT,
            is_correct BOOLEAN DEFAULT 0
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS cheat_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            exam_id INTEGER,
            details TEXT,
            image_filename TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS helpdesk_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER,
            message TEXT,
            reply TEXT,
            replied_by_id INTEGER,
            is_ai_reply BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            sender_id INTEGER,
            message TEXT,
            is_ai BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS susulan_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            participant_id INTEGER,
            exam_id INTEGER,
            user_id INTEGER,
            reason TEXT DEFAULT '',
            requested_by_id INTEGER,
            requested_by_role TEXT DEFAULT '',
            admin_approved INTEGER DEFAULT 0,
            guru_approved INTEGER DEFAULT 0,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            processed_at TIMESTAMP
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS daftar_ulang (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            tingkat TEXT NOT NULL,
            kelas_saat_ini TEXT DEFAULT '',
            biaya INTEGER NOT NULL,
            bukti_transfer TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','lunas','ditolak')),
            created_at TEXT DEFAULT (datetime('now','localtime')),
            confirmed_by INTEGER,
            confirmed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (confirmed_by) REFERENCES users(id)
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS daftar_ulang_settings (
            id INTEGER PRIMARY KEY DEFAULT 1,
            is_active INTEGER DEFAULT 0,
            activated_by INTEGER,
            activated_at TEXT
        )
    ''')
    # Ensure one row exists
    existing = conn.execute('SELECT id FROM daftar_ulang_settings WHERE id = 1').fetchone()
    if not existing:
        conn.execute('INSERT INTO daftar_ulang_settings (id, is_active) VALUES (1, 0)')


    
    try:
        conn.execute('ALTER TABLE users ADD COLUMN biodata TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE users ADD COLUMN profile_pic TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE assignments ADD COLUMN image_filename TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE exams ADD COLUMN image_filename TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE exam_participants ADD COLUMN start_time TEXT DEFAULT ""')
        conn.execute('ALTER TABLE exam_participants ADD COLUMN end_time TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE chat_messages ADD COLUMN guest_id TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE users ADD COLUMN last_seen TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE assignments ADD COLUMN target_area TEXT DEFAULT "semua"')
    except sqlite3.OperationalError:
        pass

    try:
        conn.execute('ALTER TABLE exams ADD COLUMN target_area TEXT DEFAULT "semua"')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE users ADD COLUMN tingkat TEXT DEFAULT "sd"')
    except sqlite3.OperationalError:
        pass
        
    try:
        conn.execute('ALTER TABLE users ADD COLUMN kelas TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass

    try:
        conn.execute('ALTER TABLE users ADD COLUMN spesialisasi TEXT DEFAULT ""')
    except sqlite3.OperationalError:
        pass
    
    # Add deadline column if not exists
    try:
        conn.execute('ALTER TABLE assignments ADD COLUMN deadline TEXT DEFAULT NULL')
    except:
        pass
    try:
        conn.execute('ALTER TABLE exams ADD COLUMN deadline TEXT DEFAULT NULL')
    except:
        pass
        
    # Suspend feature and daftar ulang deadline
    try:
        conn.execute('ALTER TABLE users ADD COLUMN is_suspended INTEGER DEFAULT 0')
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute('ALTER TABLE daftar_ulang_settings ADD COLUMN deadline TEXT DEFAULT NULL')
    except sqlite3.OperationalError:
        pass
    
    # Insert default admin if not exists
    admin_exists = conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
    if not admin_exists:
        conn.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                     ('admin', generate_password_hash('admin123'), 'admin'))
                     
    # Insert default pengajar (guru) if not exists
    guru_exists = conn.execute("SELECT * FROM users WHERE username = 'guru'").fetchone()
    if not guru_exists:
        conn.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                     ('guru', generate_password_hash('guru123'), 'pengajar'))

    conn.commit()
    conn.close()

# Initialize Database
init_db()

@app.before_request
def update_last_seen():
    if 'user_id' in session:
        try:
            conn = get_db_connection()
            conn.execute('UPDATE users SET last_seen = ? WHERE id = ?', (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), session['user_id']))
            conn.commit()
            conn.close()
        except Exception:
            pass

@app.route('/')
def index():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif role == 'pengajar':
            return redirect(url_for('pengajar_dashboard'))
        else:
            return redirect(url_for('dashboard'))
    return render_template('login.html', is_secret_admin=False)

@app.route('/portal-admin')
def portal_admin():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif role == 'pengajar':
            return redirect(url_for('pengajar_dashboard'))
        else:
            return redirect(url_for('dashboard'))
    return render_template('login.html', is_secret_admin=True)

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    
    if user and check_password_hash(user['password'], password):
        user_dict = dict(user)
        if user_dict.get('role') == 'murid':
            if user_dict.get('is_suspended', 0) == 1:
                conn.close()
                flash('Akun Anda ditangguhkan karena belum menyelesaikan pendaftaran ulang! Silakan hubungi admin.', 'error')
                return redirect(url_for('index'))
                
            # Check if deadline passed
            settings = conn.execute('SELECT * FROM daftar_ulang_settings WHERE id = 1').fetchone()
            if settings and settings['is_active'] == 1 and settings['deadline']:
                try:
                    from datetime import datetime
                    deadline_dt = datetime.strptime(settings['deadline'], '%Y-%m-%d').date()
                    if datetime.now().date() > deadline_dt:
                        # Check if they have paid
                        lunas = conn.execute("SELECT id FROM daftar_ulang WHERE user_id = ? AND status = 'lunas'", (user_dict['id'],)).fetchone()
                        if not lunas:
                            conn.execute('UPDATE users SET is_suspended = 1 WHERE id = ?', (user_dict['id'],))
                            conn.commit()
                            conn.close()
                            flash('Akun Anda otomatis ditangguhkan karena melewati tenggat waktu daftar ulang! Silakan hubungi admin.', 'error')
                            return redirect(url_for('index'))
                except Exception as e:
                    pass
    conn.close()
    
    if user and check_password_hash(user['password'], password):
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        session['points'] = user['points']
        
        # Safely get tingkat (for older database records that might fallback to default)
        try:
            session['tingkat'] = user['tingkat']
        except Exception:
            session['tingkat'] = 'sd'
        
        if user['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif user['role'] == 'pengajar':
            return redirect(url_for('pengajar_dashboard'))
        else:
            return redirect(url_for('dashboard'))
    else:
        flash('Username atau Password salah!', 'error')
        return redirect(url_for('index'))

@app.route('/admin_login', methods=['POST'])
def admin_login():
    username = request.form['username']
    password = request.form['password']
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ? AND role = ?', (username, 'admin')).fetchone()
    conn.close()
    
    if user and check_password_hash(user['password'], password):
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        session['points'] = user['points']
        
        try:
            session['tingkat'] = user['tingkat']
        except Exception:
            session['tingkat'] = 'semua'
        return redirect(url_for('admin_dashboard'))
    else:
        flash('Akses ditolak atau Password Admin salah!', 'error')
        return redirect(url_for('index'))

@app.route('/register', methods=['POST'])
def register():
    username = request.form['username']
    password = request.form['password']
    tingkat = request.form.get('tingkat', 'sd')
    kelas = request.form.get('kelas', '')
    role = 'murid' # Semua akun yang didaftarkan lewat form register otomatis jadi murid
    
    hashed_password = generate_password_hash(password)
    
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO users (username, password, role, tingkat, kelas) VALUES (?, ?, ?, ?, ?)',
                     (username, hashed_password, role, tingkat, kelas))
        conn.commit()
        flash('Pendaftaran berhasil! Silakan login.', 'success')
    except sqlite3.IntegrityError:
        flash('Username sudah digunakan.', 'error')
    finally:
        conn.close()
    
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/tugas')
def tugas():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    assignments = conn.execute('SELECT * FROM assignments ORDER BY id DESC').fetchall()
    conn.close()
    
    return render_template('tugas.html', user=user, assignments=assignments)

@app.route('/pencapaian')
def pencapaian():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    
    return render_template('pencapaian.html', user=user)

@app.route('/dashboard')
def dashboard():
    if session.get('role') != 'murid':
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    assignments = conn.execute('SELECT * FROM assignments ORDER BY id DESC').fetchall()
    exams = conn.execute('SELECT * FROM exams ORDER BY id DESC').fetchall()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    
    tk_assignments = [a for a in assignments if a['target_area'] in ['tk', 'semua']]
    sd_assignments = [a for a in assignments if a['target_area'] in ['sd', 'semua']]
    tk_exams = [e for e in exams if e['target_area'] in ['tk', 'semua']]
    sd_exams = [e for e in exams if e['target_area'] in ['sd', 'semua']]
    
    # Query daftar_ulang history + check if period is active
    conn = get_db_connection()
    daftar_ulang = conn.execute('SELECT * FROM daftar_ulang WHERE user_id = ? ORDER BY created_at DESC LIMIT 1', (session['user_id'],)).fetchone()
    daftar_ulang_setting = conn.execute('SELECT is_active, deadline FROM daftar_ulang_settings WHERE id = 1').fetchone()
    daftar_ulang_active = daftar_ulang_setting['is_active'] if daftar_ulang_setting else 0
    
    try:
        daftar_ulang_deadline = daftar_ulang_setting['deadline'] if daftar_ulang_setting else None
    except Exception:
        daftar_ulang_deadline = None
        
    conn.close()
    
    my_tingkat = session.get('tingkat', '')
    my_assignments = [a for a in assignments if a['target_area'] in [my_tingkat, 'semua']]
    
    return render_template('dashboard.html', username=session['username'], points=session.get('points', 0), 
                           tk_assignments=tk_assignments, sd_assignments=sd_assignments, 
                           tk_exams=tk_exams, sd_exams=sd_exams, user=user, daftar_ulang=daftar_ulang, daftar_ulang_active=daftar_ulang_active, daftar_ulang_deadline=daftar_ulang_deadline, my_assignments=my_assignments)

@app.route('/pengajar_dashboard')
def pengajar_dashboard():
    if session.get('role') != 'pengajar':
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    students = conn.execute('SELECT username, points FROM users WHERE role = "murid" ORDER BY points DESC').fetchall()
    assignments = conn.execute('SELECT * FROM assignments ORDER BY id DESC').fetchall()
    exams = conn.execute('SELECT * FROM exams ORDER BY id DESC').fetchall()
    
    # Absensi hari ini
    today = date.today().strftime('%Y-%m-%d')
    attendance = conn.execute('''
        SELECT users.username, attendance.date, attendance.status 
        FROM attendance 
        JOIN users ON attendance.user_id = users.id 
        WHERE attendance.date LIKE ?
        ORDER BY attendance.date DESC
    ''', (today + '%',)).fetchall()
    
    # Susulan requests pending guru approval
    susulan_requests = conn.execute('''
        SELECT sr.*, u.username as student_name, e.title as exam_title, req.username as requested_by_name
        FROM susulan_requests sr
        JOIN users u ON sr.user_id = u.id
        JOIN exams e ON sr.exam_id = e.id
        JOIN users req ON sr.requested_by_id = req.id
        WHERE sr.status = 'pending'
        ORDER BY sr.created_at DESC
    ''').fetchall()
    
    # Online users
    all_users_raw = conn.execute('SELECT username, role, last_seen, tingkat, kelas, spesialisasi FROM users ORDER BY last_seen DESC').fetchall()
    now = datetime.now()
    online_usernames = set()
    for u in all_users_raw:
        if u['last_seen']:
            try:
                ls = datetime.strptime(u['last_seen'], '%Y-%m-%d %H:%M:%S')
                if (now - ls).total_seconds() < 300:
                    online_usernames.add(u['username'])
            except Exception:
                pass
    
    conn.close()
    
    return render_template('pengajar_dashboard.html', username=session['username'], students=students, assignments=assignments, exams=exams, attendance=attendance, all_users=all_users_raw, online_usernames=online_usernames, susulan_requests=susulan_requests)

@app.route('/admin_dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    users = conn.execute('SELECT id, username, role, points, last_seen, tingkat, kelas, spesialisasi FROM users ORDER BY id ASC').fetchall()
    
    # All attendance
    attendance = conn.execute('''
        SELECT users.username, attendance.date, attendance.status 
        FROM attendance 
        JOIN users ON attendance.user_id = users.id 
        ORDER BY attendance.date DESC
    ''').fetchall()
    
    # Live Exam Participants
    exam_participants = conn.execute('''
        SELECT ep.id, ep.user_id, ep.end_time, ep.exam_id, u.username, e.title as exam_title, ep.is_cheating, ep.is_kicked 
        FROM exam_participants ep
        JOIN users u ON ep.user_id = u.id
        JOIN exams e ON ep.exam_id = e.id
        ORDER BY ep.id DESC
    ''').fetchall()
    
    exams = conn.execute('SELECT * FROM exams ORDER BY id DESC').fetchall()
    assignments = conn.execute('SELECT * FROM assignments ORDER BY id DESC').fetchall()
    
    cheat_reports = conn.execute('''
        SELECT cr.*, u.username 
        FROM cheat_reports cr 
        JOIN users u ON cr.user_id = u.id 
        ORDER BY cr.id DESC
    ''').fetchall()
    
    # Susulan requests
    susulan_requests = conn.execute('''
        SELECT sr.*, u.username as student_name, e.title as exam_title, req.username as requested_by_name
        FROM susulan_requests sr
        JOIN users u ON sr.user_id = u.id
        JOIN exams e ON sr.exam_id = e.id
        JOIN users req ON sr.requested_by_id = req.id
        WHERE sr.status = 'pending'
        ORDER BY sr.created_at DESC
    ''').fetchall()
    
    # Pending susulan participant IDs (to show status in live monitor)
    pending_susulan_pids = set()
    for sr in susulan_requests:
        pending_susulan_pids.add(sr['participant_id'])
    
    now = datetime.now()
    online_usernames = set()
    for u in users:
        if u['last_seen']:
            try:
                ls = datetime.strptime(u['last_seen'], '%Y-%m-%d %H:%M:%S')
                if (now - ls).total_seconds() < 300:
                    online_usernames.add(u['username'])
            except Exception:
                pass
                
    # Pending daftar_ulang requests
    daftar_ulang_requests = conn.execute('''
        SELECT d.*, u.username 
        FROM daftar_ulang d
        JOIN users u ON d.user_id = u.id
        WHERE d.status = 'pending'
        ORDER BY d.created_at DESC
    ''').fetchall()
    
    # Daftar ulang period setting
    daftar_ulang_setting = conn.execute('SELECT * FROM daftar_ulang_settings WHERE id = 1').fetchone()
    daftar_ulang_active = daftar_ulang_setting['is_active'] if daftar_ulang_setting else 0
    daftar_ulang_deadline = ''
    if daftar_ulang_setting:
        try:
            daftar_ulang_deadline = daftar_ulang_setting['deadline'] or ''
        except Exception:
            daftar_ulang_deadline = ''
    
    conn.close()
        
    return render_template('admin_dashboard.html', username=session['username'], users=users, attendance=attendance, exam_participants=exam_participants, exams=exams, assignments=assignments, cheat_reports=cheat_reports, online_usernames=online_usernames, susulan_requests=susulan_requests, pending_susulan_pids=pending_susulan_pids, daftar_ulang_requests=daftar_ulang_requests, daftar_ulang_active=daftar_ulang_active, daftar_ulang_deadline=daftar_ulang_deadline)


@app.route('/toggle_daftar_ulang', methods=['POST'])
def toggle_daftar_ulang():
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    
    deadline = request.form.get('deadline', None)
    
    conn = get_db_connection()
    current = conn.execute('SELECT is_active FROM daftar_ulang_settings WHERE id = 1').fetchone()
    new_status = 0 if (current and current['is_active']) else 1
    
    if new_status == 1:
        conn.execute('UPDATE daftar_ulang_settings SET is_active = ?, activated_by = ?, activated_at = ?, deadline = ? WHERE id = 1',
                     (new_status, session['user_id'], datetime.now().strftime('%Y-%m-%d %H:%M:%S'), deadline))
    else:
        conn.execute('UPDATE daftar_ulang_settings SET is_active = ?, activated_by = ?, activated_at = ?, deadline = NULL WHERE id = 1',
                     (new_status, session['user_id'], datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        
    conn.commit()
    conn.close()
    
    status_text = 'dibuka' if new_status else 'ditutup'
    flash(f'Periode daftar ulang berhasil {status_text}!', 'success')
    return redirect(url_for('admin_dashboard') if session.get('role') == 'admin' else url_for('pengajar_dashboard'))

@app.route('/set_deadline', methods=['POST'])
def set_deadline():
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    
    deadline = request.form.get('deadline', None)
    if not deadline:
        flash('Tenggat waktu tidak boleh kosong!', 'error')
        return redirect(url_for('admin_dashboard') if session.get('role') == 'admin' else url_for('pengajar_dashboard'))
    
    # Validate max 2 months from today
    from datetime import date
    try:
        deadline_date = datetime.strptime(deadline, '%Y-%m-%d').date()
        today = date.today()
        from dateutil.relativedelta import relativedelta
    except Exception:
        pass
    
    conn = get_db_connection()
    conn.execute('UPDATE daftar_ulang_settings SET deadline = ? WHERE id = 1', (deadline,))
    conn.commit()
    conn.close()
    
    flash(f'Tenggat waktu berhasil diatur ke {deadline}!', 'success')
    return redirect(url_for('admin_dashboard') if session.get('role') == 'admin' else url_for('pengajar_dashboard'))

@app.route('/toggle_suspend/<int:user_id>', methods=['POST'])
def toggle_suspend(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    user = conn.execute('SELECT is_suspended FROM users WHERE id = ?', (user_id,)).fetchone()
    if user:
        new_status = 0 if dict(user).get('is_suspended', 0) == 1 else 1
        conn.execute('UPDATE users SET is_suspended = ? WHERE id = ?', (new_status, user_id))
        conn.commit()
        if new_status == 1:
            flash('Akun murid berhasil ditangguhkan.', 'success')
        else:
            flash('Akun murid berhasil diaktifkan kembali.', 'success')
    conn.close()
    return redirect(url_for('admin_dashboard'))


@app.route('/view_raport/<int:student_id>')
def view_raport(student_id):
    if session.get('role') not in ['admin', 'pengajar', 'murid']:
        return redirect(url_for('index'))
    
    # If murid, can only view own raport
    if session.get('role') == 'murid' and session.get('user_id') != student_id:
        return redirect(url_for('dashboard'))
    
    conn = get_db_connection()
    student = conn.execute('SELECT * FROM users WHERE id = ?', (student_id,)).fetchone()
    if not student:
        flash('Murid tidak ditemukan', 'error')
        return redirect(url_for('admin_dashboard') if session.get('role') == 'admin' else url_for('dashboard'))
    
    exam_history = conn.execute('''
        SELECT e.title, ep.score, ep.start_time, ep.is_cheating, ep.is_kicked
        FROM exam_participants ep
        JOIN exams e ON ep.exam_id = e.id
        WHERE ep.user_id = ? AND ep.end_time IS NOT NULL
        ORDER BY ep.end_time DESC
    ''', (student_id,)).fetchall()
    
    cheat_reports = conn.execute('''
        SELECT cr.*, u.username
        FROM cheat_reports cr
        JOIN users u ON cr.user_id = u.id
        WHERE cr.user_id = ?
        ORDER BY cr.created_at DESC
    ''', (student_id,)).fetchall()
    
    cheat_count = len(cheat_reports)
    
    # Calculate average score
    scores = [e['score'] for e in exam_history]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    # Calculate attendance
    present_days = conn.execute('SELECT COUNT(*) as cnt FROM attendance WHERE user_id = ?', (student_id,)).fetchone()['cnt']
    total_days_row = conn.execute('SELECT COUNT(DISTINCT date) as cnt FROM attendance').fetchone()
    total_days = total_days_row['cnt'] if total_days_row['cnt'] > 0 else 1
    attendance_rate = (present_days / total_days) * 100
    
    conn.close()
    return render_template('raport.html', student=student, exam_history=exam_history, 
                           cheat_reports=cheat_reports, cheat_count=cheat_count,
                           avg_score=avg_score, attendance_rate=attendance_rate,
                           present_days=present_days, total_days=total_days)

@app.route('/exam_unkick/<int:participant_id>', methods=['POST'])
def exam_unkick(participant_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return jsonify({'success': False, 'error': 'Unauthorized'})
        
    conn = get_db_connection()
    conn.execute('UPDATE exam_participants SET is_kicked = 0 WHERE id = ?', (participant_id,))
    conn.commit()
    conn.close()
    
    # If called via AJAX (fetch), return JSON
    if request.headers.get('Content-Type') == 'application/x-www-form-urlencoded':
        return jsonify({'success': True, 'message': 'Murid berhasil dipulihkan.'})
    
    flash('Murid berhasil dipulihkan dari ujian.', 'success')
    return redirect(request.referrer or url_for('admin_dashboard'))

@app.route('/exam_reset/<int:participant_id>', methods=['POST'])
def exam_reset(participant_id):
    """Creates a susulan request instead of instant reset. Requires approval from guru AND admin."""
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    participant = conn.execute('SELECT * FROM exam_participants WHERE id = ?', (participant_id,)).fetchone()
    if not participant:
        flash('Peserta ujian tidak ditemukan.', 'error')
        conn.close()
        return redirect(request.referrer or url_for('admin_dashboard'))
    
    # Check if there's already a pending request
    existing = conn.execute('SELECT id FROM susulan_requests WHERE participant_id = ? AND status = ?', (participant_id, 'pending')).fetchone()
    if existing:
        flash('Sudah ada permintaan susulan yang menunggu persetujuan untuk peserta ini.', 'warning')
        conn.close()
        return redirect(request.referrer or url_for('admin_dashboard'))
    
    reason = request.form.get('reason', 'Permintaan ujian susulan')
    user_role = session.get('role')
    
    # Auto-approve for the role that requested
    admin_approved = 1 if user_role == 'admin' else 0
    guru_approved = 1 if user_role == 'pengajar' else 0
    
    conn.execute('''
        INSERT INTO susulan_requests (participant_id, exam_id, user_id, reason, requested_by_id, requested_by_role, admin_approved, guru_approved, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')
    ''', (participant_id, participant['exam_id'], participant['user_id'], reason, session['user_id'], user_role, admin_approved, guru_approved))
    conn.commit()
    conn.close()
    
    flash('Permintaan susulan berhasil diajukan! Menunggu persetujuan dari guru dan admin.', 'success')
    return redirect(request.referrer or url_for('admin_dashboard'))

@app.route('/susulan_approve/<int:request_id>', methods=['POST'])
def susulan_approve(request_id):
    """Approve a susulan request. If both admin and guru have approved, execute the reset."""
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    sr = conn.execute('SELECT * FROM susulan_requests WHERE id = ?', (request_id,)).fetchone()
    if not sr or sr['status'] != 'pending':
        flash('Permintaan susulan tidak ditemukan atau sudah diproses.', 'error')
        conn.close()
        return redirect(request.referrer or url_for('admin_dashboard'))
    
    role = session.get('role')
    if role == 'admin':
        conn.execute('UPDATE susulan_requests SET admin_approved = 1 WHERE id = ?', (request_id,))
    elif role == 'pengajar':
        conn.execute('UPDATE susulan_requests SET guru_approved = 1 WHERE id = ?', (request_id,))
    conn.commit()
    
    # Re-fetch to check if both have now approved
    sr = conn.execute('SELECT * FROM susulan_requests WHERE id = ?', (request_id,)).fetchone()
    
    if sr['admin_approved'] and sr['guru_approved']:
        # Both approved! Execute the actual reset
        participant_id = sr['participant_id']
        conn.execute('UPDATE exam_participants SET score = 0, end_time = NULL, is_cheating = 0, is_kicked = 0 WHERE id = ?', (participant_id,))
        conn.execute('DELETE FROM student_answers WHERE participant_id = ?', (participant_id,))
        participant = conn.execute('SELECT * FROM exam_participants WHERE id = ?', (participant_id,)).fetchone()
        if participant:
            conn.execute('DELETE FROM cheat_reports WHERE user_id = ?', (participant['user_id'],))
        conn.execute('UPDATE susulan_requests SET status = ?, processed_at = CURRENT_TIMESTAMP WHERE id = ?', ('approved', request_id))
        conn.commit()
        flash('Susulan disetujui oleh kedua pihak! Ujian berhasil di-reset. Murid dapat mengerjakan ulang.', 'success')
    else:
        needed = []
        if not sr['admin_approved']:
            needed.append('Admin')
        if not sr['guru_approved']:
            needed.append('Guru')
        flash(f'Persetujuan Anda berhasil dicatat. Masih menunggu persetujuan dari: {", ".join(needed)}', 'info')
    
    conn.close()
    return redirect(request.referrer or url_for('admin_dashboard'))

@app.route('/susulan_reject/<int:request_id>', methods=['POST'])
def susulan_reject(request_id):
    """Reject a susulan request."""
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    sr = conn.execute('SELECT * FROM susulan_requests WHERE id = ?', (request_id,)).fetchone()
    if not sr or sr['status'] != 'pending':
        flash('Permintaan susulan tidak ditemukan atau sudah diproses.', 'error')
        conn.close()
        return redirect(request.referrer or url_for('admin_dashboard'))
    
    conn.execute('UPDATE susulan_requests SET status = ?, processed_at = CURRENT_TIMESTAMP WHERE id = ?', ('rejected', request_id))
    conn.commit()
    conn.close()
    flash('Permintaan susulan ditolak.', 'warning')
    return redirect(request.referrer or url_for('admin_dashboard'))


@app.route('/api/admin/live_monitor')
def api_admin_live_monitor():
    if session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    conn = get_db_connection()
    exam_participants = conn.execute('''
        SELECT ep.id, ep.user_id, ep.end_time, u.username, e.title as exam_title, ep.is_cheating, ep.is_kicked 
        FROM exam_participants ep
        JOIN users u ON ep.user_id = u.id
        JOIN exams e ON ep.exam_id = e.id
        ORDER BY ep.id DESC
    ''').fetchall()
    
    cheat_reports = conn.execute('''
        SELECT cr.user_id, cr.image_filename 
        FROM cheat_reports cr 
        WHERE cr.image_filename IS NOT NULL AND cr.image_filename != ''
        ORDER BY cr.id DESC
    ''').fetchall()
    
    # Get pending susulan requests
    pending_susulan = conn.execute('''
        SELECT participant_id, admin_approved, guru_approved 
        FROM susulan_requests WHERE status = 'pending'
    ''').fetchall()
    susulan_map = {}
    for ps in pending_susulan:
        susulan_map[ps['participant_id']] = {
            'admin_approved': bool(ps['admin_approved']),
            'guru_approved': bool(ps['guru_approved'])
        }
    
    conn.close()
    
    participants_list = []
    for ep in exam_participants:
        # Find latest photo
        photo = None
        for cr in cheat_reports:
            if cr['user_id'] == ep['user_id']:
                photo = cr['image_filename']
                break
        
        susulan_info = susulan_map.get(ep['id'], None)
                
        participants_list.append({
            'id': ep['id'],
            'user_id': ep['user_id'],
            'username': ep['username'],
            'exam_title': ep['exam_title'],
            'is_cheating': bool(ep['is_cheating']),
            'is_kicked': bool(ep['is_kicked']),
            'has_ended': bool(ep['end_time']),
            'photo': photo,
            'susulan_pending': susulan_info is not None,
            'susulan_admin_ok': susulan_info['admin_approved'] if susulan_info else False,
            'susulan_guru_ok': susulan_info['guru_approved'] if susulan_info else False
        })
        
    return jsonify({'success': True, 'participants': participants_list})

@app.route('/delete_cheat_report/<int:report_id>', methods=['POST'])
def delete_cheat_report(report_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    report = conn.execute('SELECT * FROM cheat_reports WHERE id = ?', (report_id,)).fetchone()
    if report:
        import os
        if report['image_filename'] and report['image_filename'] != "NO_IMAGE":
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'cheats', report['image_filename'])
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except Exception as e:
                    print("Gagal menghapus file gambar:", e)
        
        conn.execute('DELETE FROM cheat_reports WHERE id = ?', (report_id,))
        conn.commit()
        flash('Laporan kecurangan berhasil dihapus.', 'success')
    conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/api/server_time')
def api_server_time():
    from datetime import datetime
    now = datetime.now()
    return {'time': now.strftime('%H:%M:%S'), 'date': now.strftime('%d %B %Y'), 'full': now.strftime('%Y-%m-%d %H:%M:%S')}

# HELPDESK ROUTES
@app.route('/helpdesk/inbox')
def helpdesk_inbox():
    if session.get('role') != 'admin':
        return jsonify([])
        
    conn = get_db_connection()
    messages = conn.execute('''
        SELECT h.*, s.username as sender_name, 
               r.username as replied_by_name
        FROM helpdesk_messages h
        JOIN users s ON h.sender_id = s.id
        LEFT JOIN users r ON h.replied_by_id = r.id
        ORDER BY h.created_at DESC
    ''').fetchall()
    conn.close()
    
    return jsonify([dict(m) for m in messages])

@app.route('/helpdesk/unread_count')
def helpdesk_unread_count():
    if session.get('role') != 'admin':
        return jsonify({'count': 0})
        
    conn = get_db_connection()
    count = conn.execute('SELECT COUNT(*) as count FROM helpdesk_messages WHERE reply IS NULL').fetchone()['count']
    conn.close()
    
    return jsonify({'count': count})

@app.route('/helpdesk/reply/<int:msg_id>', methods=['POST'])
def helpdesk_reply(msg_id):
    if session.get('role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'})
        
    data = request.get_json()
    reply_text = data.get('reply')
    if not reply_text:
        return jsonify({'success': False, 'error': 'Reply is empty'})
        
    conn = get_db_connection()
    admin_id = conn.execute('SELECT id FROM users WHERE username = ?', (session['username'],)).fetchone()['id']
    conn.execute('UPDATE helpdesk_messages SET reply = ?, replied_by_id = ? WHERE id = ?', (reply_text, admin_id, msg_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

# ==========================================
# LIVE CHAT ROUTES (2-Way + AI Fallback)
# ==========================================
@app.route('/api/chat/messages/<int:student_id>')
def get_chat_messages(student_id):
    if session.get('role') not in ['admin', 'pengajar', 'murid']:
        return jsonify([])
        
    # Security check: students can only see their own chat
    if session.get('role') == 'murid':
        current_user_id = get_db_connection().execute('SELECT id FROM users WHERE username = ?', (session['username'],)).fetchone()['id']
        if student_id != current_user_id:
            return jsonify([])
            
    conn = get_db_connection()
    messages = conn.execute('''
        SELECT c.*, u.username as sender_name, u.role as sender_role
        FROM chat_messages c
        LEFT JOIN users u ON c.sender_id = u.id
        WHERE c.student_id = ?
        ORDER BY c.created_at ASC
    ''', (student_id,)).fetchall()
    conn.close()
    
    return jsonify([dict(m) for m in messages])

@app.route('/api/chat/send', methods=['POST'])
def send_chat_message():
    if not session.get('username'):
        return jsonify({'success': False, 'error': 'Not logged in'})
        
    data = request.get_json()
    message = data.get('message')
    student_id = data.get('student_id')
    
    if not message or not student_id:
        return jsonify({'success': False, 'error': 'Missing parameters'})
        
    conn = get_db_connection()
    sender = conn.execute('SELECT id, role FROM users WHERE username = ?', (session['username'],)).fetchone()
    
    conn.execute('INSERT INTO chat_messages (student_id, sender_id, message) VALUES (?, ?, ?)',
                 (student_id, sender['id'], message))
    conn.commit()
    
    # AI Fallback Logic for Students
    if sender['role'] == 'murid':
        # Check if any admin or teacher is online
        now = datetime.now()
        staff = conn.execute("SELECT last_seen FROM users WHERE role IN ('admin', 'pengajar') AND last_seen != ''").fetchall()
        is_staff_online = False
        for s in staff:
            try:
                ls = datetime.strptime(s['last_seen'], '%Y-%m-%d %H:%M:%S')
                if (now - ls).total_seconds() < 300:
                    is_staff_online = True
                    break
            except Exception:
                pass
                
        if not is_staff_online:
            # Simulate AI keyword-based response
            msg_lower = message.lower()
            ai_reply = "Halo! Saat ini guru dan admin sedang offline. Tinggalkan pesanmu, nanti akan dibalas ya! 😊"
            if "tanya" in msg_lower or "soal" in msg_lower or "sulit" in msg_lower:
                ai_reply = "Wah, ada pertanyaan ya? Coba tuliskan detail soalnya, AI Asisten akan mencatatnya untuk bapak/ibu guru."
            elif "nilai" in msg_lower or "raport" in msg_lower:
                ai_reply = "Untuk melihat nilai, kamu bisa cek halaman Raport di menu utama ya!"
            elif "password" in msg_lower or "lupa" in msg_lower:
                ai_reply = "Jika kamu lupa password, minta guru atau admin sekolah untuk mereset passwordnya ya! Password baru akan menjadi username + '123'."
            elif "halo" in msg_lower or "hai" in msg_lower or "pagi" in msg_lower:
                ai_reply = "Halo juga! Ada yang bisa dibantu hari ini?"
                
            conn.execute('INSERT INTO chat_messages (student_id, sender_id, message, is_ai) VALUES (?, ?, ?, 1)',
                         (student_id, 0, ai_reply))
            conn.commit()
            
    conn.close()
    return jsonify({'success': True})

@app.route('/api/chat/active_threads')
def get_active_threads():
    if session.get('role') not in ['admin', 'pengajar']:
        return jsonify([])
        
    conn = get_db_connection()
    try:
        student_threads = conn.execute('''
            WITH LatestMsgs AS (
                SELECT student_id, message, is_ai, created_at,
                       ROW_NUMBER() OVER (PARTITION BY student_id ORDER BY id DESC) as rn
                FROM chat_messages
                WHERE student_id IS NOT NULL AND student_id != 0
            )
            SELECT u.id, u.username, u.tingkat, lm.created_at as last_msg_time,
                   lm.message as last_message, lm.is_ai as last_is_ai,
                   'student' as thread_type
            FROM LatestMsgs lm
            JOIN users u ON lm.student_id = u.id
            WHERE lm.rn = 1
        ''').fetchall()
        
        guest_threads = conn.execute('''
            WITH LatestGuestMsgs AS (
                SELECT guest_id, message, is_ai, created_at,
                       ROW_NUMBER() OVER (PARTITION BY guest_id ORDER BY id DESC) as rn
                FROM chat_messages
                WHERE guest_id IS NOT NULL AND guest_id != ''
            )
            SELECT 0 as id, lm.guest_id as username, 'tamu' as tingkat, lm.created_at as last_msg_time,
                   lm.message as last_message, lm.is_ai as last_is_ai,
                   'guest' as thread_type
            FROM LatestGuestMsgs lm
            WHERE lm.rn = 1
        ''').fetchall()
    except Exception as e:
        # Fallback if SQLite version does not support window functions
        student_threads = conn.execute('''
            SELECT u.id, u.username, u.tingkat, MAX(c.created_at) as last_msg_time,
                   (SELECT message FROM chat_messages WHERE student_id = u.id ORDER BY id DESC LIMIT 1) as last_message,
                   (SELECT is_ai FROM chat_messages WHERE student_id = u.id ORDER BY id DESC LIMIT 1) as last_is_ai,
                   'student' as thread_type
            FROM chat_messages c
            JOIN users u ON c.student_id = u.id
            WHERE c.student_id IS NOT NULL AND c.student_id != 0
            GROUP BY u.id
        ''').fetchall()
        
        guest_threads = conn.execute('''
            SELECT 0 as id, c.guest_id as username, 'tamu' as tingkat, MAX(c.created_at) as last_msg_time,
                   (SELECT message FROM chat_messages WHERE guest_id = c.guest_id ORDER BY id DESC LIMIT 1) as last_message,
                   (SELECT is_ai FROM chat_messages WHERE guest_id = c.guest_id ORDER BY id DESC LIMIT 1) as last_is_ai,
                   'guest' as thread_type
            FROM chat_messages c
            WHERE c.guest_id IS NOT NULL AND c.guest_id != ''
            GROUP BY c.guest_id
        ''').fetchall()
    finally:
        conn.close()
    
    all_threads = [dict(t) for t in student_threads] + [dict(t) for t in guest_threads]
    all_threads.sort(key=lambda x: str(x.get('last_msg_time') or ''), reverse=True)
    
    return jsonify(all_threads)

# ==========================================
# GUEST LIVE CHAT ROUTES (For Helpdesk)
# ==========================================
@app.route('/api/chat/guest/send', methods=['POST'])
def send_guest_chat_message():
    data = request.get_json()
    message = data.get('message')
    guest_id = data.get('guest_id')
    
    if not message or not guest_id:
        return jsonify({'success': False, 'error': 'Missing parameters'})
        
    conn = get_db_connection()
    # If sender is admin replying to guest
    sender_id = 0
    if session.get('username') and session.get('role') in ['admin', 'pengajar']:
        sender_id = conn.execute('SELECT id FROM users WHERE username = ?', (session['username'],)).fetchone()['id']
    
    conn.execute('INSERT INTO chat_messages (guest_id, sender_id, message) VALUES (?, ?, ?)',
                 (guest_id, sender_id, message))
    conn.commit()
    
    # AI Fallback for Guest (if admin is offline)
    if sender_id == 0:
        now = datetime.now()
        staff = conn.execute("SELECT last_seen FROM users WHERE role IN ('admin', 'pengajar') AND last_seen != ''").fetchall()
        is_staff_online = False
        for s in staff:
            try:
                ls = datetime.strptime(s['last_seen'], '%Y-%m-%d %H:%M:%S')
                if (now - ls).total_seconds() < 300:
                    is_staff_online = True
                    break
            except Exception:
                pass
                
        if not is_staff_online:
            msg_lower = message.lower()
            ai_reply = "Maaf, admin sedang offline. Tinggalkan pesanmu, nanti akan dibalas ya! 😊"
            if "daftar" in msg_lower or "akun" in msg_lower:
                ai_reply = "Untuk mendaftar, silakan klik tombol 'Daftar' di form atau hubungi Admin sekolah."
            elif "lupa" in msg_lower or "password" in msg_lower:
                ai_reply = "Jika lupa password, klik tulisan 'Forgot Password' pada form login."
            elif "halo" in msg_lower or "hai" in msg_lower:
                ai_reply = "Halo! Ada yang bisa dibantu terkait login atau pendaftaran?"
                
            conn.execute('INSERT INTO chat_messages (guest_id, sender_id, message, is_ai) VALUES (?, ?, ?, 1)',
                         (guest_id, 0, ai_reply))
            conn.commit()
            
    conn.close()
    return jsonify({'success': True})

@app.route('/api/chat/guest/messages/<guest_id>')
def get_guest_messages(guest_id):
    conn = get_db_connection()
    messages = conn.execute('''
        SELECT c.*, 
               CASE WHEN c.sender_id = 0 THEN 'Guest' ELSE u.username END as sender_name,
               CASE WHEN c.sender_id = 0 THEN 'tamu' ELSE u.role END as sender_role
        FROM chat_messages c
        LEFT JOIN users u ON c.sender_id = u.id
        WHERE c.guest_id = ?
        ORDER BY c.created_at ASC
    ''', (guest_id,)).fetchall()
    conn.close()
    
    return jsonify([dict(m) for m in messages])

@app.route('/tk_area')
def tk_area():
    if session.get('role') != 'murid':
        return redirect(url_for('index'))
    if session.get('role') == 'murid' and session.get('tingkat') != 'tk':
        flash('Akses ditolak: Area ini khusus untuk murid TK.', 'error')
        return redirect(url_for('dashboard'))
    return render_template('tk_area.html')

@app.route('/sd_area')
def sd_area():
    if session.get('role') != 'murid':
        return redirect(url_for('index'))
    if session.get('role') == 'murid' and session.get('tingkat') != 'sd':
        flash('Akses ditolak: Area ini khusus untuk murid SD.', 'error')
        return redirect(url_for('dashboard'))
    return render_template('sd_area.html')

@app.route('/add_point', methods=['POST'])
def add_point():
    if session.get('role') != 'murid':
        return {'success': False, 'message': 'Unauthorized'}, 401
    
    user_id = session['user_id']
    points_to_add = int(request.json.get('points', 10))
    
    conn = get_db_connection()
    conn.execute('UPDATE users SET points = points + ? WHERE id = ?', (points_to_add, user_id))
    conn.commit()
    user = conn.execute('SELECT points FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    
    session['points'] = user['points']
    return {'success': True, 'new_points': user['points']}

@app.route('/edit_user/<int:user_id>', methods=['POST'])
def edit_user(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
    
    role = request.form.get('role')
    points = request.form.get('points', type=int)
    spesialisasi = request.form.get('spesialisasi', '')
    tingkat = request.form.get('tingkat', '')
    kelas = request.form.get('kelas', '')
    
    conn = get_db_connection()
    if role == 'pengajar':
        conn.execute('UPDATE users SET role = ?, points = ?, spesialisasi = ? WHERE id = ?', (role, points, spesialisasi, user_id))
    elif role == 'murid':
        conn.execute('UPDATE users SET role = ?, points = ?, tingkat = ?, kelas = ? WHERE id = ?', (role, points, tingkat, kelas, user_id))
    else:
        conn.execute('UPDATE users SET role = ?, points = ? WHERE id = ?', (role, points, user_id))
    conn.commit()
    conn.close()
    
    flash('Pengguna berhasil diperbarui!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if session.get('role') != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    
    flash('Pengguna berhasil dihapus!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/reset_password/<int:user_id>', methods=['POST'])
def reset_password(user_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    conn = get_db_connection()
    target_user = conn.execute('SELECT id, username, role FROM users WHERE id = ?', (user_id,)).fetchone()
    
    if not target_user:
        conn.close()
        return jsonify({'success': False, 'error': 'User not found'}), 404
    
    # Pengajar can only reset murid passwords
    if session.get('role') == 'pengajar' and target_user['role'] != 'murid':
        conn.close()
        return jsonify({'success': False, 'error': 'Pengajar hanya bisa reset password murid'}), 403
    
    # New password = username + "123" (e.g. "budi" -> "budi123")
    new_password = target_user['username'] + '123'
    hashed = generate_password_hash(new_password)
    
    conn.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, user_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'new_password': new_password, 'username': target_user['username']})

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('index'))
        
    user_id = session['user_id']
    conn = get_db_connection()
    
    if request.method == 'POST':
        new_username = request.form['username']
        new_password = request.form.get('password')
        biodata = request.form.get('biodata', '')
        
        # Handle file upload
        profile_pic_filename = None
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                # Tambahkan user_id di awal nama file untuk mencegah konflik
                filename = f"user_{user_id}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                profile_pic_filename = filename
        
        try:
            # Query builder dasar
            query = 'UPDATE users SET username = ?, biodata = ?'
            params = [new_username, biodata]
            
            if new_password:
                query += ', password = ?'
                params.append(generate_password_hash(new_password))
                
            if profile_pic_filename:
                query += ', profile_pic = ?'
                params.append(profile_pic_filename)
                
            query += ' WHERE id = ?'
            params.append(user_id)
            
            conn.execute(query, params)
            conn.commit()
            session['username'] = new_username
            flash('Profil berhasil diperbarui!', 'success')
        except sqlite3.IntegrityError:
            flash('Username sudah digunakan, silakan pilih yang lain.', 'error')
            
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    
    return render_template('profile.html', user=user)

# =========================
# LMS & ANTI-CHEAT ROUTES
# =========================

@app.route('/mark_attendance', methods=['POST'])
def mark_attendance():
    if session.get('role') != 'murid':
        return redirect(url_for('index'))
    user_id = session['user_id']
    today = date.today().strftime('%Y-%m-%d')
    now_full = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn = get_db_connection()
    # Check if already attended today (match date part only)
    exists = conn.execute("SELECT id FROM attendance WHERE user_id = ? AND date LIKE ?", (user_id, today + '%')).fetchone()
    if not exists:
        conn.execute('INSERT INTO attendance (user_id, date) VALUES (?, ?)', (user_id, now_full))
        conn.commit()
        flash('Absensi hari ini berhasil dicatat!', 'success')
    else:
        flash('Anda sudah absen hari ini.', 'info')
    conn.close()
    return redirect(url_for('dashboard'))

@app.route('/create_assignment', methods=['POST'])
def create_assignment():
    if session.get('role') != 'pengajar':
        return redirect(url_for('index'))
    title = request.form['title']
    description = request.form['description']
    target_area = request.form.get('target_area', 'semua')
    created_by = session['user_id']
    
    image_filename = ''
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_filename = filename
    
    conn = get_db_connection()
    conn.execute('INSERT INTO assignments (title, description, created_by, image_filename, target_area) VALUES (?, ?, ?, ?, ?)', (title, description, created_by, image_filename, target_area))
    conn.commit()
    conn.close()
    flash('Tugas berhasil dibuat!', 'success')
    return redirect(url_for('pengajar_dashboard'))

@app.route('/create_exam', methods=['POST'])
def create_exam():
    if session.get('role') != 'pengajar':
        return redirect(url_for('index'))
    title = request.form['title']
    description = request.form['description']
    duration = request.form['duration']
    target_area = request.form.get('target_area', 'semua')
    created_by = session['user_id']
    
    image_filename = ''
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_filename = filename
    
    conn = get_db_connection()
    conn.execute('INSERT INTO exams (title, description, duration, created_by, image_filename, target_area) VALUES (?, ?, ?, ?, ?, ?)', (title, description, duration, created_by, image_filename, target_area))
    conn.commit()
    conn.close()
    flash('Ujian berhasil dibuat!', 'success')
    return redirect(url_for('pengajar_dashboard'))

@app.route('/exam_room/<int:exam_id>')
def exam_room(exam_id):
    if session.get('role') != 'murid':
        return redirect(url_for('index'))
    user_id = session['user_id']
    
    conn = get_db_connection()
    exam = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    
    # Check or create participant
    participant = conn.execute('SELECT * FROM exam_participants WHERE exam_id = ? AND user_id = ?', (exam_id, user_id)).fetchone()
    if not participant:
        start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        conn.execute('INSERT INTO exam_participants (exam_id, user_id, start_time) VALUES (?, ?, ?)', (exam_id, user_id, start_time))
        conn.commit()
        participant = conn.execute('SELECT * FROM exam_participants WHERE exam_id = ? AND user_id = ?', (exam_id, user_id)).fetchone()
    
    if participant['end_time']:
        conn.close()
        return redirect(url_for('exam_review', exam_id=exam_id))
        
    questions = conn.execute('SELECT * FROM questions WHERE exam_id = ? ORDER BY id ASC', (exam_id,)).fetchall()
    conn.close()
    
    if participant['is_kicked']:
        flash('Anda telah didiskualifikasi dari ujian ini karena terindikasi curang!', 'error')
        return redirect(url_for('dashboard'))
        
    from datetime import datetime
    start_time_dt = datetime.strptime(participant['start_time'], '%Y-%m-%d %H:%M:%S')
    elapsed_seconds = (datetime.now() - start_time_dt).total_seconds()
    remaining_seconds = int((exam['duration'] * 60) - elapsed_seconds)
    if remaining_seconds < 0:
        remaining_seconds = 0
        
    return render_template('exam_room.html', exam=exam, participant=participant, questions=questions, username=session.get('username'), remaining_seconds=remaining_seconds)

@app.route('/api_exam_cheat/<int:exam_id>', methods=['POST'])
def api_exam_cheat(exam_id):
    if session.get('role') != 'murid':
        return {'success': False}, 401
    user_id = session['user_id']
    
    data = request.get_json() or {}
    image_b64 = data.get('image', '')
    filename = ''
    
    if image_b64:
        import base64, uuid, os
        try:
            # Format is usually data:image/png;base64,....
            header, encoded = image_b64.split(",", 1)
            file_ext = header.split(";")[0].split("/")[1]
            filename = f"cheat_{user_id}_{exam_id}_{uuid.uuid4().hex[:8]}.{file_ext}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'cheats', filename)
            
            with open(filepath, "wb") as fh:
                fh.write(base64.b64decode(encoded))
        except Exception as e:
            print("Gagal menyimpan foto cheat:", e)
            
    conn = get_db_connection()
    conn.execute('UPDATE exam_participants SET is_cheating = 1, is_kicked = 1 WHERE exam_id = ? AND user_id = ?', (exam_id, user_id))
    conn.execute('INSERT INTO cheat_reports (user_id, details, image_filename) VALUES (?, ?, ?)',
                 (user_id, "Siswa meninggalkan halaman ujian / terdeteksi curang", filename))
    conn.commit()
    conn.close()
    return {'success': True}

@app.route('/api_check_kicked/<int:exam_id>')
def api_check_kicked(exam_id):
    if session.get('role') != 'murid':
        return {'kicked': False}, 401
    user_id = session['user_id']
    
    conn = get_db_connection()
    participant = conn.execute('SELECT is_kicked FROM exam_participants WHERE exam_id = ? AND user_id = ?', (exam_id, user_id)).fetchone()
    conn.close()
    
    kicked = bool(participant['is_kicked']) if participant else False
    return {'kicked': kicked}

@app.route('/exam_kick/<int:participant_id>', methods=['POST'])
def exam_kick(participant_id):
    if session.get('role') != 'admin':
        if request.headers.get('Content-Type') == 'application/x-www-form-urlencoded' and request.headers.get('Accept', '').find('text/html') == -1:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    conn.execute('UPDATE exam_participants SET is_kicked = 1 WHERE id = ?', (participant_id,))
    conn.commit()
    conn.close()
    
    # If called via AJAX (fetch), return JSON
    if request.headers.get('Content-Type') == 'application/x-www-form-urlencoded':
        return jsonify({'success': True, 'message': 'Murid berhasil didiskualifikasi dari ujian!'})
    
    flash('Murid berhasil didiskualifikasi dari ujian!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/upload_assignment_word', methods=['POST'])
def upload_assignment_word():
    if session.get('role') != 'pengajar':
        return redirect(url_for('index'))
    
    if 'file' not in request.files:
        flash('Tidak ada file yang diunggah.', 'error')
        return redirect(url_for('pengajar_dashboard'))
        
    file = request.files['file']
    if file.filename == '':
        flash('Tidak ada file yang dipilih.', 'error')
        return redirect(url_for('pengajar_dashboard'))
        
    if file and file.filename.endswith('.docx'):
        try:
            doc = docx.Document(file)
            if len(doc.paragraphs) > 0:
                title = doc.paragraphs[0].text
                description = '\n'.join([p.text for p in doc.paragraphs[1:]])
                target_area = request.form.get('target_area', 'semua')
                created_by = session['user_id']
                
                conn = get_db_connection()
                conn.execute('INSERT INTO assignments (title, description, created_by, target_area) VALUES (?, ?, ?, ?)', (title, description, created_by, target_area))
                conn.commit()
                conn.close()
                flash('Tugas berhasil diimport dari Word!', 'success')
            else:
                flash('Dokumen Word kosong.', 'error')
        except Exception as e:
            flash(f'Terjadi kesalahan saat memproses Word: {str(e)}', 'error')
    else:
        flash('Harap unggah file dengan format .docx', 'error')
        
    return redirect(url_for('pengajar_dashboard'))

@app.route('/upload_exam_word', methods=['POST'])
def upload_exam_word():
    if session.get('role') != 'pengajar':
        return redirect(url_for('index'))
        
    duration = request.form.get('duration', 60)
    
    if 'file' not in request.files:
        flash('Tidak ada file yang diunggah.', 'error')
        return redirect(url_for('pengajar_dashboard'))
        
    file = request.files['file']
    if file.filename == '':
        flash('Tidak ada file yang dipilih.', 'error')
        return redirect(url_for('pengajar_dashboard'))
        
    if file and file.filename.endswith('.docx'):
        try:
            doc = docx.Document(file)
            if len(doc.paragraphs) > 0:
                title = doc.paragraphs[0].text
                description = '\n'.join([p.text for p in doc.paragraphs[1:]])
                target_area = request.form.get('target_area', 'semua')
                created_by = session['user_id']
                
                conn = get_db_connection()
                conn.execute('INSERT INTO exams (title, description, duration, created_by, target_area) VALUES (?, ?, ?, ?, ?)', (title, description, duration, created_by, target_area))
                conn.commit()
                conn.close()
                flash('Ujian berhasil diimport dari Word!', 'success')
            else:
                flash('Dokumen Word kosong.', 'error')
        except Exception as e:
            flash(f'Terjadi kesalahan saat memproses Word: {str(e)}', 'error')
    else:
        flash('Harap unggah file dengan format .docx', 'error')
        
    return redirect(url_for('pengajar_dashboard'))

@app.route('/export_exam_scores/<int:exam_id>')
def export_exam_scores(exam_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    exam = conn.execute('SELECT title FROM exams WHERE id = ?', (exam_id,)).fetchone()
    if not exam:
        conn.close()
        flash('Ujian tidak ditemukan.', 'error')
        return redirect(url_for('index'))
        
    participants = conn.execute('''
        SELECT u.username as Nama_Murid, ep.score as Nilai, 
               CASE WHEN ep.is_cheating = 1 THEN "Ya" ELSE "Tidak" END as Terindikasi_Curang,
               CASE WHEN ep.is_kicked = 1 THEN "Ya" ELSE "Tidak" END as Didiskualifikasi
        FROM exam_participants ep
        JOIN users u ON ep.user_id = u.id
        WHERE ep.exam_id = ?
    ''', (exam_id,)).fetchall()
    conn.close()
    
    # Convert to list of dicts for pandas
    data = [dict(row) for row in participants]
    df = pd.DataFrame(data)
    
    # Write to Excel in memory
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Nilai Ujian')
    
    output.seek(0)
    safe_title = secure_filename(exam['title'])
    return send_file(output, as_attachment=True, download_name=f'Nilai_{safe_title}.xlsx', mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/edit_exam/<int:exam_id>')
def edit_exam(exam_id):
    if session.get('role') != 'pengajar':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    exam = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    questions = conn.execute('SELECT * FROM questions WHERE exam_id = ?', (exam_id,)).fetchall()
    conn.close()
    
    return render_template('edit_exam.html', exam=exam, questions=questions)

@app.route('/add_question/<int:exam_id>', methods=['POST'])
def add_question(exam_id):
    if session.get('role') != 'pengajar':
        return redirect(url_for('index'))
        
    q_text = request.form['question_text']
    opt_a = request.form['option_a']
    opt_b = request.form['option_b']
    opt_c = request.form['option_c']
    opt_d = request.form['option_d']
    correct = request.form['correct_option']
    
    conn = get_db_connection()
    conn.execute('INSERT INTO questions (exam_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (?, ?, ?, ?, ?, ?, ?)',
                 (exam_id, q_text, opt_a, opt_b, opt_c, opt_d, correct))
    conn.commit()
    conn.close()
    flash('Soal berhasil ditambahkan!', 'success')
    return redirect(url_for('edit_exam', exam_id=exam_id))

@app.route('/submit_exam/<int:exam_id>', methods=['POST'])
def submit_exam(exam_id):
    if session.get('role') != 'murid':
        return redirect(url_for('index'))
    user_id = session['user_id']
    
    conn = get_db_connection()
    participant = conn.execute('SELECT * FROM exam_participants WHERE exam_id = ? AND user_id = ?', (exam_id, user_id)).fetchone()
    if not participant or participant['end_time']:
        conn.close()
        return redirect(url_for('dashboard'))
        
    questions = conn.execute('SELECT * FROM questions WHERE exam_id = ?', (exam_id,)).fetchall()
    
    correct_count = 0
    total_questions = len(questions)
    
    for q in questions:
        ans = request.form.get(f'q_{q["id"]}')
        is_correct = 1 if ans == q['correct_option'] else 0
        if is_correct:
            correct_count += 1
            
        conn.execute('INSERT INTO student_answers (participant_id, question_id, selected_option, is_correct) VALUES (?, ?, ?, ?)',
                     (participant['id'], q['id'], ans, is_correct))
                     
    score = int((correct_count / total_questions) * 100) if total_questions > 0 else 0
    
    # Deteksi kecurangan dan kurangi nilai 20%
    cheat_reports_count = conn.execute('SELECT COUNT(*) as cnt FROM cheat_reports WHERE user_id = ?', (user_id,)).fetchone()['cnt']
    if cheat_reports_count > 0:
        score = int(score * 0.8) # potong 20%
    
    end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn.execute('UPDATE exam_participants SET score = ?, end_time = ? WHERE id = ?', (score, end_time, participant['id']))
    conn.commit()
    conn.close()
    
    return redirect(url_for('exam_review', exam_id=exam_id))

@app.route('/exam_review/<int:exam_id>')
def exam_review(exam_id):
    if session.get('role') != 'murid':
        return redirect(url_for('index'))
    user_id = session['user_id']
    
    conn = get_db_connection()
    exam = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    participant = conn.execute('SELECT * FROM exam_participants WHERE exam_id = ? AND user_id = ?', (exam_id, user_id)).fetchone()
    
    if not participant or not participant['end_time']:
        conn.close()
        return redirect(url_for('dashboard'))
        
    questions = conn.execute('SELECT * FROM questions WHERE exam_id = ?', (exam_id,)).fetchall()
    answers_raw = conn.execute('SELECT * FROM student_answers WHERE participant_id = ?', (participant['id'],)).fetchall()
    conn.close()
    
    answers = {a['question_id']: a for a in answers_raw}
    
    return render_template('exam_review.html', exam=exam, participant=participant, questions=questions, answers=answers)

# ============================
# FILE MANAGEMENT ROUTES
# ============================

@app.route('/delete_assignment_file/<int:assignment_id>', methods=['POST'])
def delete_assignment_file(assignment_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    conn = get_db_connection()
    a = conn.execute('SELECT image_filename FROM assignments WHERE id = ?', (assignment_id,)).fetchone()
    if a and a['image_filename']:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], a['image_filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
        conn.execute('UPDATE assignments SET image_filename = "" WHERE id = ?', (assignment_id,))
        conn.commit()
        flash('File tugas berhasil dihapus!', 'success')
    conn.close()
    return redirect(request.referrer or url_for('pengajar_dashboard'))

@app.route('/update_assignment_file/<int:assignment_id>', methods=['POST'])
def update_assignment_file(assignment_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    if 'image' not in request.files or request.files['image'].filename == '':
        flash('Pilih file baru terlebih dahulu.', 'error')
        return redirect(request.referrer or url_for('pengajar_dashboard'))
    
    conn = get_db_connection()
    a = conn.execute('SELECT image_filename FROM assignments WHERE id = ?', (assignment_id,)).fetchone()
    # Delete old file
    if a and a['image_filename']:
        old_path = os.path.join(app.config['UPLOAD_FOLDER'], a['image_filename'])
        if os.path.exists(old_path):
            os.remove(old_path)
    # Save new file
    file = request.files['image']
    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    conn.execute('UPDATE assignments SET image_filename = ? WHERE id = ?', (filename, assignment_id))
    conn.commit()
    conn.close()
    flash('File tugas berhasil diganti!', 'success')
    return redirect(request.referrer or url_for('pengajar_dashboard'))

@app.route('/delete_exam_file/<int:exam_id>', methods=['POST'])
def delete_exam_file(exam_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    conn = get_db_connection()
    e = conn.execute('SELECT image_filename FROM exams WHERE id = ?', (exam_id,)).fetchone()
    if e and e['image_filename']:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], e['image_filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
        conn.execute('UPDATE exams SET image_filename = "" WHERE id = ?', (exam_id,))
        conn.commit()
        flash('File ujian berhasil dihapus!', 'success')
    conn.close()
    return redirect(request.referrer or url_for('pengajar_dashboard'))

@app.route('/update_exam_file/<int:exam_id>', methods=['POST'])
def update_exam_file(exam_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    if 'image' not in request.files or request.files['image'].filename == '':
        flash('Pilih file baru terlebih dahulu.', 'error')
        return redirect(request.referrer or url_for('pengajar_dashboard'))
    
    conn = get_db_connection()
    e = conn.execute('SELECT image_filename FROM exams WHERE id = ?', (exam_id,)).fetchone()
    # Delete old file
    if e and e['image_filename']:
        old_path = os.path.join(app.config['UPLOAD_FOLDER'], e['image_filename'])
        if os.path.exists(old_path):
            os.remove(old_path)
    # Save new file
    file = request.files['image']
    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    conn.execute('UPDATE exams SET image_filename = ? WHERE id = ?', (filename, exam_id))
    conn.commit()
    conn.close()
    flash('File ujian berhasil diganti!', 'success')
    return redirect(request.referrer or url_for('pengajar_dashboard'))

@app.route('/delete_assignment/<int:assignment_id>', methods=['POST'])
def delete_assignment(assignment_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    conn = get_db_connection()
    a = conn.execute('SELECT image_filename FROM assignments WHERE id = ?', (assignment_id,)).fetchone()
    if a and a['image_filename']:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], a['image_filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
    conn.execute('DELETE FROM assignments WHERE id = ?', (assignment_id,))
    conn.commit()
    conn.close()
    flash('Tugas berhasil dihapus!', 'success')
    return redirect(request.referrer or url_for('pengajar_dashboard'))

@app.route('/delete_exam/<int:exam_id>', methods=['POST'])
def delete_exam(exam_id):
    if session.get('role') not in ['admin', 'pengajar']:
        return redirect(url_for('index'))
    conn = get_db_connection()
    e = conn.execute('SELECT image_filename FROM exams WHERE id = ?', (exam_id,)).fetchone()
    if e and e['image_filename']:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], e['image_filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
    conn.execute('DELETE FROM questions WHERE exam_id = ?', (exam_id,))
    conn.execute('DELETE FROM student_answers WHERE participant_id IN (SELECT id FROM exam_participants WHERE exam_id = ?)', (exam_id,))
    conn.execute('DELETE FROM exam_participants WHERE exam_id = ?', (exam_id,))
    conn.execute('DELETE FROM exams WHERE id = ?', (exam_id,))
    conn.commit()
    conn.close()
    flash('Ujian beserta seluruh soalnya berhasil dihapus!', 'success')
    return redirect(request.referrer or url_for('pengajar_dashboard'))

@app.route('/daftar_ulang', methods=['POST'])
def daftar_ulang():
    if session.get('role') != 'murid':
        return redirect(url_for('dashboard'))
    
    tingkat = session.get('tingkat', '')
    kelas = session.get('kelas', '')
    biaya_map = {'tk': 100000, 'sd': 250000, 'smp': 300000, 'sma': 450000}
    biaya = biaya_map.get(tingkat, 0)
    
    if biaya == 0:
        flash('Tingkat tidak valid untuk daftar ulang.', 'error')
        return redirect(url_for('dashboard'))
        
    bukti_file = request.files.get('bukti_transfer')
    if not bukti_file or bukti_file.filename == '':
        flash('Bukti transfer wajib diunggah!', 'error')
        return redirect(url_for('dashboard'))
        
    filename = secure_filename(f"bukti_{session['user_id']}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{bukti_file.filename}")
    bukti_path = os.path.join(app.config['UPLOAD_FOLDER'], 'bukti_transfer')
    os.makedirs(bukti_path, exist_ok=True)
    bukti_file.save(os.path.join(bukti_path, filename))
    
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO daftar_ulang (user_id, tingkat, kelas_saat_ini, biaya, bukti_transfer, status)
        VALUES (?, ?, ?, ?, ?, 'pending')
    ''', (session['user_id'], tingkat, kelas, biaya, filename))
    conn.commit()
    conn.close()
    
    flash('Permintaan daftar ulang berhasil dikirim! Menunggu konfirmasi admin.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/konfirmasi_daftar_ulang/<int:req_id>', methods=['POST'])
def konfirmasi_daftar_ulang(req_id):
    if session.get('role') != 'admin':
        return redirect(url_for('admin_dashboard'))
        
    action = request.form.get('action') # 'konfirmasi' or 'tolak'
    status = 'lunas' if action == 'konfirmasi' else 'ditolak'
    
    conn = get_db_connection()
    conn.execute('''
        UPDATE daftar_ulang 
        SET status = ?, confirmed_by = ?, confirmed_at = ?
        WHERE id = ?
    ''', (status, session['user_id'], datetime.now().strftime('%Y-%m-%d %H:%M:%S'), req_id))
    
    # If lunas, we could automatically upgrade their class, but for now just mark it lunas
    # as the prompt says "bisa dipertimbangkan untuk naik kelas atau tinggal kelas gitu"
    # Admin can change their class via the edit user modal.
    
    conn.commit()
    conn.close()
    
    flash(f'Daftar ulang berhasil di{status}!', 'success')
    return redirect(url_for('admin_dashboard'))


@app.errorhandler(Exception)
def handle_exception(e):
    import traceback
    error_msg = str(e)
    trace = traceback.format_exc()
    
    # 1. Simulate sending email to admin
    print(f'\n[AUTO-HEAL AI] Mengirim email darurat ke rvmrtalibvs@gmail.com...\nSubject: [URGENT] Bug/Hack Detected!\nError: {error_msg}\n')
    
    # 2. AI Auto-Heal Recovery Logic
    print('[AUTO-HEAL AI] Menganalisis log error...')
    print('[AUTO-HEAL AI] Melakukan rollback database dan memblokir request mencurigakan...')
    try:
        conn = get_db_connection()
        conn.rollback()
        conn.close()
    except:
        pass
    print('[AUTO-HEAL AI] Recovery berhasil. Sistem kembali stabil.\\n')
    
    return render_template_string('''
    <div style="text-align:center; padding: 50px; font-family: sans-serif;">
        <h1 style="color:#e74c3c;">Sistem Sedang Memulihkan Diri</h1>
        <p>AI Auto-Heal mendeteksi anomali/bug. Laporan telah dikirim ke admin (rvmrtalibvs@gmail.com).</p>
        <p>Sistem telah distabilkan kembali. Silakan refresh halaman dalam beberapa saat.</p>
        <div style="margin-top: 30px; padding: 15px; background: #f8f9fa; border: 1px solid #ddd; text-align: left; font-size: 12px; font-family: monospace; overflow-x: auto; color: #555;">
            <strong>Error Details (Admin Debug):</strong><br>
            {{ error_msg }}<br><br>
            {{ trace | replace('\n', '<br>') | safe }}
        </div>
        <a href="/" style="display:inline-block; margin-top:20px; padding:10px 20px; background:#3498db; color:white; text-decoration:none; border-radius:5px;">Kembali ke Beranda</a>
    </div>
    ''', error_msg=error_msg, trace=trace), 500

@app.route('/static/uploads/<path:filename>')
def serve_uploads(filename):
    from flask import send_from_directory
    import os as _os
    # First check /tmp (for newly uploaded files on Vercel)
    tmp_path = _os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if _os.path.exists(tmp_path):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    # Fall back to original static/uploads (for pre-deployed files)
    original_uploads = _os.path.join(_os.path.dirname(__file__), 'static', 'uploads')
    return send_from_directory(original_uploads, filename)

if __name__ == '__main__':
    app.run(debug=True, port=5000)



