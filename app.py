import os
from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash
from flask_cors import CORS
from werkzeug.utils import secure_filename
from functools import wraps
from config import Config
from database import get_db_connection, init_db, add_sample_data
from ai_service import generate_ai_response, save_document, save_questionnaire

app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['UPLOAD_FOLDER'] = Config.UPLOAD_FOLDER

# Enable CORS for all routes
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Ensure upload folder exists
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

def login_required(f):
    """Decorator to require login for admin routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ============== ADMIN ROUTES ==============

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Admin login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == Config.ADMIN_USERNAME and password == Config.ADMIN_PASSWORD:
            session['logged_in'] = True
            flash('Welcome to the Admin Panel!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'error')
    
    return render_template('admin/login.html')

@app.route('/admin/logout')
def admin_logout():
    """Admin logout"""
    session.pop('logged_in', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('admin_login'))

@app.route('/admin')
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    """Admin dashboard showing all companies"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT c.*, 
               COUNT(DISTINCT d.id) as doc_count,
               COUNT(DISTINCT q.id) as qa_count
        FROM companies c
        LEFT JOIN documents d ON c.id = d.company_id
        LEFT JOIN questionnaires q ON c.id = q.company_id
        GROUP BY c.id
        ORDER BY c.created_at DESC
    ''')
    companies = cursor.fetchall()
    conn.close()
    
    return render_template('admin/dashboard.html', companies=companies)

@app.route('/admin/company/add', methods=['GET', 'POST'])
@login_required
def admin_add_company():
    """Add new company"""
    if request.method == 'POST':
        company_code = request.form.get('company_code', '').strip().upper()
        company_name = request.form.get('company_name', '').strip()
        system_prompt = request.form.get('system_prompt', '').strip()
        
        if not company_code or not company_name:
            flash('Company code and name are required.', 'error')
            return render_template('admin/add_company.html')
        
        api_endpoint = f'/api/chat/{company_code}'
        
        if not system_prompt:
            system_prompt = f'You are a helpful assistant for {company_name}. Answer questions based on the provided documents only.'
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO companies (company_code, company_name, api_endpoint, system_prompt)
                VALUES (?, ?, ?, ?)
            ''', (company_code, company_name, api_endpoint, system_prompt))
            conn.commit()
            flash(f'Company "{company_name}" added successfully!', 'success')
            return redirect(url_for('admin_dashboard'))
        except Exception as e:
            flash(f'Error adding company: {str(e)}', 'error')
        finally:
            conn.close()
    
    return render_template('admin/add_company.html')

@app.route('/admin/company/<int:company_id>')
@login_required
def admin_view_company(company_id):
    """View company details"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM companies WHERE id = ?', (company_id,))
    company = cursor.fetchone()
    
    if not company:
        flash('Company not found.', 'error')
        return redirect(url_for('admin_dashboard'))
    
    cursor.execute('SELECT * FROM documents WHERE company_id = ? ORDER BY uploaded_at DESC', (company_id,))
    documents = cursor.fetchall()
    
    cursor.execute('SELECT * FROM questionnaires WHERE company_id = ? ORDER BY created_at DESC', (company_id,))
    questionnaires = cursor.fetchall()
    
    cursor.execute('SELECT * FROM chat_logs WHERE company_id = ? ORDER BY created_at DESC LIMIT 50', (company_id,))
    chat_logs = cursor.fetchall()
    
    conn.close()
    
    return render_template('admin/view_company.html', 
                         company=company, 
                         documents=documents, 
                         questionnaires=questionnaires,
                         chat_logs=chat_logs)

@app.route('/admin/company/<int:company_id>/upload', methods=['POST'])
@login_required
def admin_upload_document(company_id):
    """Upload document for a company"""
    if 'file' not in request.files:
        flash('No file selected.', 'error')
        return redirect(url_for('admin_view_company', company_id=company_id))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected.', 'error')
        return redirect(url_for('admin_view_company', company_id=company_id))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        
        # Create company-specific folder
        company_folder = os.path.join(Config.UPLOAD_FOLDER, str(company_id))
        os.makedirs(company_folder, exist_ok=True)
        
        file_path = os.path.join(company_folder, filename)
        file.save(file_path)
        
        file_ext = filename.rsplit('.', 1)[1].lower()
        
        if file_ext == 'pdf':
            doc_id, extracted_text = save_document(company_id, filename, file_path, 'pdf')
            if extracted_text:
                flash(f'PDF "{filename}" uploaded and processed successfully!', 'success')
            else:
                flash(f'PDF "{filename}" uploaded but no text could be extracted.', 'warning')
        elif file_ext in ['xlsx', 'xls']:
            qa_count = save_questionnaire(company_id, file_path)
            if qa_count > 0:
                flash(f'Excel file processed! {qa_count} Q&A pairs imported.', 'success')
            else:
                flash('Excel file uploaded but no Q&A pairs could be extracted. Ensure columns are named "question" and "answer".', 'warning')
    else:
        flash('Invalid file type. Only PDF and Excel files are allowed.', 'error')
    
    return redirect(url_for('admin_view_company', company_id=company_id))

@app.route('/admin/company/<int:company_id>/edit', methods=['GET', 'POST'])
@login_required
def admin_edit_company(company_id):
    """Edit company details"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM companies WHERE id = ?', (company_id,))
    company = cursor.fetchone()
    
    if not company:
        flash('Company not found.', 'error')
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        company_name = request.form.get('company_name', '').strip()
        system_prompt = request.form.get('system_prompt', '').strip()
        
        cursor.execute('''
            UPDATE companies SET company_name = ?, system_prompt = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (company_name, system_prompt, company_id))
        conn.commit()
        flash('Company updated successfully!', 'success')
        return redirect(url_for('admin_view_company', company_id=company_id))
    
    conn.close()
    return render_template('admin/edit_company.html', company=company)

@app.route('/admin/company/<int:company_id>/delete', methods=['POST'])
@login_required
def admin_delete_company(company_id):
    """Delete a company and all its data"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM companies WHERE id = ?', (company_id,))
    conn.commit()
    conn.close()
    
    # Remove uploaded files
    company_folder = os.path.join(Config.UPLOAD_FOLDER, str(company_id))
    if os.path.exists(company_folder):
        import shutil
        shutil.rmtree(company_folder)
    
    flash('Company deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/document/<int:doc_id>/delete', methods=['POST'])
@login_required
def admin_delete_document(doc_id):
    """Delete a document"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT company_id, file_path FROM documents WHERE id = ?', (doc_id,))
    doc = cursor.fetchone()
    
    if doc:
        company_id = doc['company_id']
        file_path = doc['file_path']
        
        cursor.execute('DELETE FROM documents WHERE id = ?', (doc_id,))
        conn.commit()
        
        if os.path.exists(file_path):
            os.remove(file_path)
        
        flash('Document deleted successfully!', 'success')
        conn.close()
        return redirect(url_for('admin_view_company', company_id=company_id))
    
    conn.close()
    flash('Document not found.', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/questionnaire/<int:qa_id>/delete', methods=['POST'])
@login_required
def admin_delete_questionnaire(qa_id):
    """Delete a questionnaire entry"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT company_id FROM questionnaires WHERE id = ?', (qa_id,))
    qa = cursor.fetchone()
    
    if qa:
        company_id = qa['company_id']
        cursor.execute('DELETE FROM questionnaires WHERE id = ?', (qa_id,))
        conn.commit()
        flash('Q&A entry deleted successfully!', 'success')
        conn.close()
        return redirect(url_for('admin_view_company', company_id=company_id))
    
    conn.close()
    flash('Q&A entry not found.', 'error')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/widget/<company_code>')
@login_required
def admin_get_widget(company_code):
    """Get embeddable widget code for a company"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM companies WHERE company_code = ?', (company_code,))
    company = cursor.fetchone()
    conn.close()
    
    if not company:
        flash('Company not found.', 'error')
        return redirect(url_for('admin_dashboard'))
    
    return render_template('admin/widget_code.html', company=company)

# ============== CHAT API ROUTES ==============

@app.route('/api/chat/<company_code>', methods=['POST', 'OPTIONS'])
def chat_api(company_code):
    """Main chat API endpoint for each company"""
    if request.method == 'OPTIONS':
        return jsonify({'status': 'ok'}), 200
    
    data = request.get_json()
    
    if not data or 'message' not in data:
        return jsonify({
            'success': False,
            'error': 'Message is required'
        }), 400
    
    user_message = data['message'].strip()
    
    if not user_message:
        return jsonify({
            'success': False,
            'error': 'Message cannot be empty'
        }), 400
    
    # Generate AI response
    response = generate_ai_response(company_code, user_message)
    
    return jsonify({
        'success': True,
        'response': response,
        'company_code': company_code
    })

@app.route('/api/companies', methods=['GET'])
def list_companies():
    """List all companies (public info only)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT company_code, company_name, api_endpoint FROM companies')
    companies = cursor.fetchall()
    conn.close()
    
    return jsonify({
        'success': True,
        'companies': [dict(c) for c in companies]
    })

# ============== WIDGET/DEMO ROUTES ==============

@app.route('/demo/<company_code>')
def demo_widget(company_code):
    """Demo page for testing the chatbot widget"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM companies WHERE company_code = ?', (company_code,))
    company = cursor.fetchone()
    conn.close()
    
    if not company:
        return "Company not found", 404
    
    return render_template('demo/widget_demo.html', company=company)

@app.route('/')
def home():
    """Home page"""
    return render_template('home.html')

# ============== INITIALIZATION ==============

if __name__ == '__main__':
    # Initialize database
    init_db()
    add_sample_data()
    
    print("\n" + "="*60)
    print("🤖 Multi-Tenant Chatbot System Started!")
    print("="*60)
    print("\n📍 Access Points:")
    print("   • Home: http://localhost:5000/")
    print("   • Admin Panel: http://localhost:5000/admin")
    print("   • Demo Widget (Campus A): http://localhost:5000/demo/CAMPUS_A")
    print("   • Demo Widget (Campus B): http://localhost:5000/demo/CAMPUS_B")
    print("\n🔑 Default Admin Credentials:")
    print(f"   • Username: {Config.ADMIN_USERNAME}")
    print(f"   • Password: {Config.ADMIN_PASSWORD}")
    print("\n⚠️  Remember to set your GEMINI_API_KEY in .env file!")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
