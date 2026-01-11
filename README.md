# 🤖 Multi-Tenant Chatbot System

A powerful, fully-functional multi-tenant chatbot system with Python Flask backend, admin panel, and embeddable widgets for multiple organizations.

## 🌟 Features

- **Multi-Tenant Architecture**: Each company/campus gets isolated data and API endpoint
- **PDF Knowledge Base**: Upload PDFs and AI will answer questions from them
- **Excel Q&A Import**: Import FAQ from Excel files with question/answer columns
- **Admin Panel**: Full web-based admin interface for managing companies
- **Embeddable Widgets**: Ready-to-use chat widgets for any website
- **AI-Powered**: Uses Google Gemini API for intelligent responses
- **Chat Logging**: Track all conversations for analytics
- **Modern UI**: Beautiful, responsive dark-themed interface

## 📁 Project Structure

```
chatbot/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── database.py            # SQLite database setup
├── ai_service.py          # AI/Gemini integration
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
├── templates/
│   ├── base.html          # Base template
│   ├── home.html          # Home page
│   ├── admin/
│   │   ├── login.html     # Admin login
│   │   ├── dashboard.html # Company dashboard
│   │   ├── add_company.html
│   │   ├── view_company.html
│   │   ├── edit_company.html
│   │   └── widget_code.html
│   └── demo/
│       └── widget_demo.html
├── static/
│   └── widget.js          # Embeddable widget script
├── widgets/
│   ├── campus_a_widget.html  # Standalone Alpha University widget
│   └── campus_b_widget.html  # Standalone Beta College widget
└── uploads/               # Uploaded files storage
```

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Create virtual environment (optional but recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file in the project root:

```env
# Get your free API key from https://makersuite.google.com/app/apikey
GEMINI_API_KEY=your_gemini_api_key_here

# Flask secret key (change this!)
SECRET_KEY=your-secret-key-change-me

# Admin credentials
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

### 3. Run the Application

```bash
python app.py
```

The server will start at `http://localhost:5000`

## 📍 Access Points

| URL | Description |
|-----|-------------|
| http://localhost:5000/ | Home page |
| http://localhost:5000/admin | Admin panel login |
| http://localhost:5000/demo/CAMPUS_A | Alpha University demo |
| http://localhost:5000/demo/CAMPUS_B | Beta College demo |

## 🔐 Default Admin Credentials

- **Username**: admin
- **Password**: admin123

## 📖 How to Use

### 1. Login to Admin Panel

Go to `/admin` and login with your credentials.

### 2. Add a New Company

- Click "Add Company"
- Enter company code (e.g., `MY_CAMPUS`)
- Enter company name
- Optionally customize the system prompt
- Click "Create Company"

### 3. Upload Documents

- Go to company details page
- Upload PDF files for the knowledge base
- Upload Excel files with Q&A pairs (columns: `question`, `answer`)

### 4. Get Widget Code

- Click "Get Widget" on the company card
- Copy the embed code
- Paste it before `</body>` on your website

### 5. Test the Chatbot

- Click "Live Demo" to test the chatbot
- Ask questions based on your uploaded documents

## 🔌 API Reference

### Chat Endpoint

```http
POST /api/chat/{company_code}
Content-Type: application/json

{
    "message": "Your question here"
}
```

**Response:**
```json
{
    "success": true,
    "response": "AI generated answer...",
    "company_code": "CAMPUS_A"
}
```

### List Companies

```http
GET /api/companies
```

## 📦 Embedding the Widget

### Option 1: Using the Widget Script

Add this code before `</body>`:

```html
<script>
(function() {
    var script = document.createElement('script');
    script.src = 'http://your-server.com/static/widget.js';
    script.setAttribute('data-company-code', 'YOUR_COMPANY_CODE');
    script.setAttribute('data-api-url', 'http://your-server.com/api/chat/YOUR_COMPANY_CODE');
    script.setAttribute('data-company-name', 'Your Company Name');
    document.body.appendChild(script);
})();
</script>
```

### Option 2: Standalone HTML

Use the pre-built widgets in `/widgets/` folder:
- `campus_a_widget.html` - Alpha University themed
- `campus_b_widget.html` - Beta College themed

Just update the `API_URL` in the script section.

## 📝 Excel Q&A Format

Create an Excel file with two columns:

| question | answer |
|----------|--------|
| What are your admission requirements? | Students need to have completed... |
| When does the semester start? | The fall semester begins in September... |

## 🎨 Customization

### Widget Colors

Edit the `data-primary-color` and `data-secondary-color` attributes:

```html
script.setAttribute('data-primary-color', '#667eea');
script.setAttribute('data-secondary-color', '#764ba2');
```

### System Prompt

Customize the AI behavior by editing the system prompt in the admin panel.

## 🛠️ Tech Stack

- **Backend**: Python Flask
- **Database**: SQLite
- **AI**: Google Gemini API
- **Frontend**: HTML, CSS, JavaScript
- **PDF Processing**: PyPDF2
- **Excel Processing**: Pandas, OpenPyXL

## 📋 Requirements

- Python 3.8+
- Google Gemini API key (free tier available)

## 🔒 Security Notes

1. Change the default admin credentials in production
2. Use a strong SECRET_KEY
3. Consider using HTTPS in production
4. Store API keys securely

## 📄 License

MIT License - Feel free to use and modify!

---

Made with ❤️ for multi-tenant chatbot deployments
