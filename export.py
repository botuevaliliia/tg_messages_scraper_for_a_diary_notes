"""Export journal entries to various formats."""
from pathlib import Path
from datetime import datetime
from typing import Optional
import markdown2
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

from config import JOURNAL_DIR


class JournalExporter:
    """Export journal entries to different formats."""
    
    def __init__(self):
        self.export_dir = JOURNAL_DIR / "exports"
        self.export_dir.mkdir(exist_ok=True)
    
    def export_to_markdown(self, content: str, date: datetime) -> Path:
        """Export to Markdown file (.md)"""
        filename = self.export_dir / f"{date.strftime('%Y-%m-%d')}.md"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        return filename
    
    def export_to_docx(self, content: str, date: datetime) -> Path:
        """Export to Microsoft Word format (.docx)"""
        filename = self.export_dir / f"{date.strftime('%Y-%m-%d')}.docx"
        
        # Create document
        doc = Document()
        
        # Set document margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)
        
        # Parse markdown content
        lines = content.split('\n')
        
        for line in lines:
            if not line.strip():
                continue
            
            # Title (starts with single #)
            if line.startswith('# ') and not line.startswith('## '):
                title = line.replace('# ', '')
                p = doc.add_paragraph(title)
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.runs[0].font.size = Pt(18)
                p.runs[0].font.bold = True
                doc.add_paragraph()  # Empty line
            
            # Heading (starts with ##)
            elif line.startswith('## '):
                heading = line.replace('## ', '')
                p = doc.add_paragraph(heading)
                p.runs[0].font.size = Pt(14)
                p.runs[0].font.bold = True
            
            # Bullet point
            elif line.strip().startswith('- '):
                text = line.strip().replace('- ', '')
                doc.add_paragraph(text, style='List Bullet')
            
            # Regular paragraph
            else:
                doc.add_paragraph(line)
        
        doc.save(str(filename))
        return filename
    
    def export_to_html(self, content: str, date: datetime) -> Path:
        """Export to HTML format (can be opened in Pages)"""
        filename = self.export_dir / f"{date.strftime('%Y-%m-%d')}.html"
        
        # Convert markdown to HTML
        html_content = markdown2.markdown(content, extras=['fenced-code-blocks', 'tables'])
        
        # Add CSS styling
        full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Journal Entry - {date.strftime('%B %d, %Y')}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            max-width: 800px;
            margin: 40px auto;
            padding: 20px;
            line-height: 1.6;
            color: #333;
        }}
        h1 {{
            text-align: center;
            color: #2c3e50;
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #2980b9;
            margin-top: 30px;
        }}
        p {{
            margin: 15px 0;
        }}
        ul {{
            margin: 15px 0;
            padding-left: 30px;
        }}
        li {{
            margin: 8px 0;
        }}
        @media print {{
            body {{
                margin: 0;
                padding: 20px;
            }}
        }}
    </style>
</head>
<body>
{html_content}
</body>
</html>"""
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(full_html)
        
        return filename
    
    def export_to_pdf(self, content: str, date: datetime) -> Optional[Path]:
        """Export to PDF format"""
        try:
            from weasyprint import HTML, CSS
            
            # First create HTML
            html_file = self.export_to_html(content, date)
            
            # Convert to PDF
            filename = self.export_dir / f"{date.strftime('%Y-%m-%d')}.pdf"
            
            HTML(filename=str(html_file)).write_pdf(str(filename))
            
            return filename
        except ImportError:
            print("⚠️  PDF export requires weasyprint. Install with: pip install weasyprint")
            return None
        except Exception as e:
            print(f"⚠️  PDF export failed: {e}")
            return None
    
    def export_all_formats(self, content: str, date: datetime) -> dict:
        """Export to all available formats"""
        results = {}
        
        print(f"\n📤 Exporting journal entry for {date.strftime('%Y-%m-%d')}...")
        
        # Markdown
        try:
            md_file = self.export_to_markdown(content, date)
            results['markdown'] = md_file
            print(f"  ✅ Markdown: {md_file}")
        except Exception as e:
            print(f"  ❌ Markdown failed: {e}")
        
        # Word
        try:
            docx_file = self.export_to_docx(content, date)
            results['docx'] = docx_file
            print(f"  ✅ Word: {docx_file}")
        except Exception as e:
            print(f"  ❌ Word failed: {e}")
        
        # HTML
        try:
            html_file = self.export_to_html(content, date)
            results['html'] = html_file
            print(f"  ✅ HTML: {html_file}")
        except Exception as e:
            print(f"  ❌ HTML failed: {e}")
        
        # PDF
        try:
            pdf_file = self.export_to_pdf(content, date)
            if pdf_file:
                results['pdf'] = pdf_file
                print(f"  ✅ PDF: {pdf_file}")
        except Exception as e:
            print(f"  ⚠️  PDF skipped: {e}")
        
        print(f"\n✨ Exported to {len(results)} format(s)")
        print(f"📁 Location: {self.export_dir}")
        
        return results
