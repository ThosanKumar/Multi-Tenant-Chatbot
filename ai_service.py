import os
from google import genai
from PyPDF2 import PdfReader
import pandas as pd
from config import Config
from database import get_db_connection

def extract_text_from_pdf(file_path):
    """Extract text content from a PDF file"""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text.strip()
    except Exception as e:
        print(f"Error extracting PDF text: {e}")
        return ""

def extract_qa_from_excel(file_path):
    """Extract Q&A pairs from Excel file"""
    try:
        df = pd.read_excel(file_path)
        # Assuming columns are 'question' and 'answer' (case insensitive)
        df.columns = df.columns.str.lower().str.strip()
        
        if 'question' not in df.columns or 'answer' not in df.columns:
            # Try first two columns as question and answer
            if len(df.columns) >= 2:
                df.columns = ['question', 'answer'] + list(df.columns[2:])
            else:
                return []
        
        qa_pairs = []
        for _, row in df.iterrows():
            if pd.notna(row.get('question')) and pd.notna(row.get('answer')):
                qa_pairs.append({
                    'question': str(row['question']).strip(),
                    'answer': str(row['answer']).strip()
                })
        return qa_pairs
    except Exception as e:
        print(f"Error extracting Excel data: {e}")
        return []

def get_company_context(company_code):
    """Get all document content and Q&A for a company"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get company info
    cursor.execute('SELECT * FROM companies WHERE company_code = ?', (company_code,))
    company = cursor.fetchone()
    
    if not company:
        conn.close()
        return None, None, None
    
    # Get document texts
    cursor.execute('SELECT extracted_text FROM documents WHERE company_id = ?', (company['id'],))
    documents = cursor.fetchall()
    document_text = "\n\n".join([doc['extracted_text'] for doc in documents if doc['extracted_text']])
    
    # Get Q&A pairs
    cursor.execute('SELECT question, answer FROM questionnaires WHERE company_id = ?', (company['id'],))
    qa_pairs = cursor.fetchall()
    qa_text = "\n".join([f"Q: {qa['question']}\nA: {qa['answer']}" for qa in qa_pairs])
    
    conn.close()
    
    full_context = ""
    if document_text:
        full_context += f"=== DOCUMENT CONTENT ===\n{document_text}\n\n"
    if qa_text:
        full_context += f"=== FREQUENTLY ASKED QUESTIONS ===\n{qa_text}\n"
    
    return company, full_context, company['system_prompt']

def generate_ai_response(company_code, user_question):
    """Generate AI response using Google Gemini API (new SDK)"""
    try:
        # Get API key from config
        api_key = Config.GEMINI_API_KEY
        if not api_key or api_key == 'your_api_key_here':
            return "Error: API key not configured. Please set GEMINI_API_KEY in environment variables."
        
        # Get company context
        company, context, system_prompt = get_company_context(company_code)
        
        if not company:
            return f"Error: Company with code '{company_code}' not found."
        
        if not context:
            return "I'm sorry, but there are no documents or FAQ available for this company yet. Please contact the administrator."
        
        # Create the client with the API key
        client = genai.Client(api_key=api_key)
        
        # Get model from config
        model_name = Config.GEMINI_MODEL
        
        # Build the prompt
        full_prompt = f"""{system_prompt}

IMPORTANT INSTRUCTIONS:
1. Only answer based on the information provided below.
2. If the answer is not found in the provided content, politely say you don't have that information.
3. Be helpful, concise, and accurate.
4. If asked about something not in the documents, suggest contacting the institution directly.

{context}

USER QUESTION: {user_question}

Please provide a helpful response based on the above content:"""
        
        # Generate response using new SDK
        response = client.models.generate_content(
            model=model_name,
            contents=full_prompt
        )
        
        response_text = response.text
        
        # Log the chat
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO chat_logs (company_id, user_question, bot_response)
            VALUES (?, ?, ?)
        ''', (company['id'], user_question, response_text))
        conn.commit()
        conn.close()
        
        return response_text
        
    except Exception as e:
        print(f"Error generating AI response: {e}")
        return f"I'm sorry, I encountered an error processing your request. Please try again later. Error: {str(e)}"

def save_document(company_id, filename, file_path, file_type):
    """Save document info to database and extract text"""
    extracted_text = ""
    
    if file_type == 'pdf':
        extracted_text = extract_text_from_pdf(file_path)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO documents (company_id, filename, file_path, file_type, extracted_text)
        VALUES (?, ?, ?, ?, ?)
    ''', (company_id, filename, file_path, file_type, extracted_text))
    
    conn.commit()
    doc_id = cursor.lastrowid
    conn.close()
    
    return doc_id, extracted_text

def save_questionnaire(company_id, file_path):
    """Save Q&A from Excel to database"""
    qa_pairs = extract_qa_from_excel(file_path)
    
    if not qa_pairs:
        return 0
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    for qa in qa_pairs:
        cursor.execute('''
            INSERT INTO questionnaires (company_id, question, answer)
            VALUES (?, ?, ?)
        ''', (company_id, qa['question'], qa['answer']))
    
    conn.commit()
    conn.close()
    
    return len(qa_pairs)
