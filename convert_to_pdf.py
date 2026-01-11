"""
Simple Markdown to PDF converter with wide margins
"""

from fpdf import FPDF
import os
import re

class DocPDF(FPDF):
    def __init__(self, title):
        super().__init__()
        self.doc_title = title
        self.set_margins(15, 15, 15)  # Wider margins
        self.set_auto_page_break(auto=True, margin=20)
        
    def header(self):
        if self.page_no() > 1:
            self.set_font('Helvetica', 'I', 8)
            self.set_text_color(120, 120, 120)
            self.cell(0, 8, self.doc_title[:50], align='C', new_x="LMARGIN", new_y="NEXT")
            
    def footer(self):
        self.set_y(-12)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, f'Page {self.page_no()}', align='C')

    def clean(self, text):
        # Keep only safe ASCII
        result = ""
        for c in str(text):
            if 32 <= ord(c) <= 126:
                result += c
            elif c in '\n\t':
                result += ' '
        # Clean markdown syntax
        result = re.sub(r'\*\*([^*]+)\*\*', r'\1', result)
        result = re.sub(r'\*([^*]+)\*', r'\1', result)
        result = re.sub(r'`([^`]+)`', r'\1', result)
        result = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', result)
        return result.strip()


def convert_file(md_path, pdf_path, title):
    with open(md_path, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()
    
    pdf = DocPDF(title)
    
    # Title page
    pdf.add_page()
    pdf.set_y(80)
    pdf.set_font('Helvetica', 'B', 20)
    pdf.set_text_color(30, 30, 80)
    clean_title = pdf.clean(title)
    pdf.multi_cell(0, 12, clean_title, align='C')
    
    pdf.ln(10)
    pdf.set_draw_color(100, 100, 200)
    pdf.set_line_width(0.8)
    pdf.line(60, pdf.get_y(), 150, pdf.get_y())
    
    pdf.ln(15)
    pdf.set_font('Helvetica', '', 11)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 8, "Multi-Tenant AI Chatbot System", align='C')
    
    pdf.ln(20)
    pdf.set_font('Helvetica', 'I', 10)
    from datetime import datetime
    pdf.cell(0, 8, datetime.now().strftime('%B %d, %Y'), align='C')
    
    # Content
    pdf.add_page()
    
    lines = content.split('\n')
    in_code = False
    code_lines = []
    
    for line in lines:
        # Code blocks
        if line.strip().startswith('```'):
            if in_code:
                in_code = False
                if code_lines:
                    pdf.set_font('Courier', '', 7)
                    pdf.set_fill_color(245, 245, 245)
                    for cl in code_lines[:10]:
                        safe = pdf.clean(cl)[:50]
                        if safe:
                            try:
                                pdf.cell(0, 4, "  " + safe, fill=True, new_x="LMARGIN", new_y="NEXT")
                            except:
                                pass
                    if len(code_lines) > 10:
                        pdf.cell(0, 4, "  ...", fill=True, new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(2)
                code_lines = []
            else:
                in_code = True
            continue
        
        if in_code:
            code_lines.append(line)
            continue
        
        stripped = line.strip()
        safe = pdf.clean(stripped)
        
        if not safe:
            continue
        
        try:
            # Headers
            if stripped.startswith('# '):
                pdf.ln(5)
                pdf.set_font('Helvetica', 'B', 14)
                pdf.set_text_color(30, 30, 80)
                pdf.multi_cell(0, 8, safe[2:][:60])
                pdf.set_draw_color(100, 100, 200)
                pdf.line(15, pdf.get_y(), 60, pdf.get_y())
                pdf.ln(3)
                
            elif stripped.startswith('## '):
                pdf.ln(4)
                pdf.set_font('Helvetica', 'B', 12)
                pdf.set_text_color(40, 40, 100)
                pdf.multi_cell(0, 7, safe[3:][:60])
                pdf.ln(2)
                
            elif stripped.startswith('### '):
                pdf.ln(3)
                pdf.set_font('Helvetica', 'B', 11)
                pdf.set_text_color(50, 50, 120)
                pdf.multi_cell(0, 6, safe[4:][:60])
                
            elif stripped.startswith('#### '):
                pdf.ln(2)
                pdf.set_font('Helvetica', 'BI', 10)
                pdf.set_text_color(60, 60, 60)
                pdf.multi_cell(0, 5, safe[5:][:60])
                
            elif stripped == '---':
                pdf.ln(3)
                pdf.set_draw_color(180, 180, 180)
                pdf.line(15, pdf.get_y(), 195, pdf.get_y())
                pdf.ln(3)
                
            elif stripped.startswith(('- ', '* ')):
                pdf.set_font('Helvetica', '', 9)
                pdf.set_text_color(40, 40, 40)
                pdf.cell(5, 4, "-")
                pdf.multi_cell(0, 4, safe[2:][:100])
                
            elif re.match(r'^\d+\.', stripped):
                pdf.set_font('Helvetica', '', 9)
                pdf.set_text_color(40, 40, 40)
                num = re.match(r'^(\d+)\.', stripped).group(1)
                txt = re.sub(r'^\d+\.\s*', '', safe)[:100]
                pdf.cell(8, 4, f"{num}.")
                pdf.multi_cell(0, 4, txt)
                
            elif '|' in stripped and stripped.startswith('|'):
                parts = [p.strip()[:15] for p in stripped.split('|')[1:-1] if p.strip()]
                if parts and not all(set(p) <= set('-: ') for p in parts):
                    pdf.set_font('Helvetica', '', 8)
                    pdf.set_text_color(50, 50, 50)
                    row = " | ".join(parts[:4])
                    pdf.cell(0, 4, row[:70], new_x="LMARGIN", new_y="NEXT")
                    
            elif safe:
                pdf.set_font('Helvetica', '', 9)
                pdf.set_text_color(40, 40, 40)
                pdf.multi_cell(0, 4, safe[:150])
                
        except Exception:
            continue
    
    pdf.output(pdf_path)


def main():
    docs = 'docs'
    out = os.path.join(docs, 'pdf')
    os.makedirs(out, exist_ok=True)
    
    files = [
        ('README.md', 'Project_Documentation.pdf', 'Project Documentation'),
        ('ARCHITECTURE.md', 'System_Architecture.pdf', 'System Architecture'),
        ('INTERVIEW_QA.md', 'Interview_Questions.pdf', 'Interview Questions'),
        ('LIBRARIES_CONCEPTS.md', 'Libraries_Concepts.pdf', 'Libraries and Concepts'),
        ('USER_MANUAL.md', 'User_Manual.pdf', 'User Manual'),
    ]
    
    print("\n" + "="*50)
    print("  Converting Documentation to PDFs")
    print("="*50 + "\n")
    
    ok = 0
    for md, pdf, title in files:
        src = os.path.join(docs, md)
        dst = os.path.join(out, pdf)
        if os.path.exists(src):
            try:
                convert_file(src, dst, title)
                print(f"  [OK] {pdf}")
                ok += 1
            except Exception as e:
                print(f"  [--] {md}: {str(e)[:35]}")
    
    print(f"\n  Converted: {ok}/{len(files)}")
    print(f"  Location: {os.path.abspath(out)}")
    print("="*50 + "\n")


if __name__ == '__main__':
    main()
