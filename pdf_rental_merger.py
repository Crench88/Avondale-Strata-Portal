#!/usr/bin/env python3
"""
PDF Rental Data Merger
Extracts rental information from PDF files and merges with current database data
"""

import os
import re
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib import colors

try:
    import PyPDF2
    PDF_READER_AVAILABLE = True
except ImportError:
    try:
        import pdfplumber
        PDF_READER_AVAILABLE = True
    except ImportError:
        PDF_READER_AVAILABLE = False

def extract_rental_data_from_pdf(pdf_path):
    """
    Extract rental data from a PDF file
    Returns a dictionary with extracted information
    """
    if not PDF_READER_AVAILABLE:
        print("Warning: No PDF reading library available. Install PyPDF2 or pdfplumber.")
        return None
    
    try:
        rental_data = {}
        
        # Try pdfplumber first (more reliable for text extraction)
        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() or ""
        except ImportError:
            # Fall back to PyPDF2
            import PyPDF2
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text()
        
        # Extract common rental information using regex patterns
        patterns = {
            'booking_id': r'(?:booking\s*(?:id|#)|rental\s*(?:id|#))[:\s]*#?(\d+)',
            'name': r'(?:renter|name|tenant)[:\s]+([A-Za-z\s]+?)(?:\n|unit|phone|email|$)',
            'unit_number': r'(?:unit|suite)[:\s#]*([A-Za-z0-9]+)',
            'phone': r'(?:phone|tel)[:\s]*([0-9\(\)\-\s\.]+)',
            'email': r'(?:email)[:\s]*([a-zA-Z0-9\._%+-]+@[a-zA-Z0-9\.-]+\.[a-zA-Z]{2,})',
            'vehicle_type': r'(?:vehicle\s*type|type)[:\s]*(RV|V|rv|v)',
            'license_number': r'(?:license|plate)[:\s]*([A-Za-z0-9\-\s]+)',
            'stall_number': r'(?:stall)[:\s]*([A-Za-z0-9]+)',
            'rental_date': r'(?:date|rental\s*date)[:\s]*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}|\d{4}[\/\-]\d{1,2}[\/\-]\d{1,2})',
            'rental_rate': r'(?:rate|cost|fee)[:\s]*\$?(\d+\.?\d*)',
            'length': r'(?:length|size)[:\s]*(\d+\s*ft|\d+\s*feet|\d+\')',
            'notes': r'(?:notes|comments|description)[:\s]*([^\n]+)',
        }
        
        # Clean up text for better matching
        text = text.replace('\n', ' ').replace('\r', ' ')
        text = re.sub(r'\s+', ' ', text)  # Replace multiple spaces with single space
        
        # Extract data using patterns
        for key, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1).strip()
                # Clean up the extracted value
                if key in ['name']:
                    value = re.sub(r'\s+', ' ', value).title()
                elif key in ['vehicle_type']:
                    value = value.upper()
                elif key in ['phone']:
                    value = re.sub(r'[^\d\(\)\-\s]', '', value)
                elif key in ['email']:
                    value = value.lower()
                
                rental_data[key] = value
        
        # Additional text processing for specific patterns
        # Look for address information
        address_match = re.search(r'(?:address)[:\s]+([^,\n]+(?:,\s*[^,\n]+)*)', text, re.IGNORECASE)
        if address_match:
            rental_data['address'] = address_match.group(1).strip()
        
        # Look for status information
        status_match = re.search(r'(?:status)[:\s]+(active|completed|cancelled|pending)', text, re.IGNORECASE)
        if status_match:
            rental_data['status'] = status_match.group(1).lower()
        
        return rental_data
        
    except Exception as e:
        print(f"Error extracting data from PDF {pdf_path}: {str(e)}")
        return None

def merge_with_database_data(extracted_data, db_rental_data):
    """
    Merge extracted PDF data with existing database data
    Priority: Database data takes precedence, PDF data fills in missing fields
    """
    merged_data = {}
    
    # Start with database data
    if db_rental_data:
        merged_data.update(db_rental_data)
    
    # Fill in missing fields from PDF data
    if extracted_data:
        for key, value in extracted_data.items():
            if value and (key not in merged_data or not merged_data.get(key)):
                merged_data[key] = value
    
    return merged_data

def generate_rv_rental_form(rental_data, output_filename=None):
    """
    Generate a comprehensive RV rental form with merged data
    """
    if not output_filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"rv_rental_form_{timestamp}.pdf"
    
    try:
        # Create the PDF
        doc = SimpleDocTemplate(output_filename, pagesize=letter,
                              leftMargin=0.5*inch, rightMargin=0.5*inch,
                              topMargin=0.5*inch, bottomMargin=0.5*inch)
        story = []
        
        # Get styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=12,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=12,
            spaceAfter=6,
            spaceBefore=8,
            textColor=colors.darkblue
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=3,
            leading=12
        )
        
        # Title
        story.append(Paragraph("RV RENTAL AGREEMENT", title_style))
        story.append(Spacer(1, 12))
        
        # Rental Information
        story.append(Paragraph("Rental Information", heading_style))
        
        rental_info_data = [
            ['Rental ID:', rental_data.get('id', rental_data.get('booking_id', 'N/A')), 
             'Date:', rental_data.get('rental_date', 'N/A')],
            ['Vehicle Type:', rental_data.get('vehicle_type', 'N/A'), 
             'Rate:', f"${rental_data.get('rental_rate', '0.00')}"],
            ['Length:', rental_data.get('length', 'N/A'), 
             'Stall Number:', rental_data.get('stall_number', 'N/A')],
            ['License Number:', rental_data.get('license_number', 'N/A'), 
             'Status:', rental_data.get('status', 'Active').title()]
        ]
        
        rental_table = Table(rental_info_data, colWidths=[1.5*inch, 2.5*inch, 1*inch, 2*inch])
        rental_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('BACKGROUND', (2, 0), (2, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
        ]))
        
        story.append(rental_table)
        story.append(Spacer(1, 12))
        
        # Renter Information
        story.append(Paragraph("Renter Information", heading_style))
        
        # Determine if resident or non-resident
        is_resident = rental_data.get('unit_number') is not None
        
        if is_resident:
            renter_data = [
                ['Type:', 'Resident (R)', 'Unit Number:', rental_data.get('unit_number', 'N/A')],
                ['Resident Name:', rental_data.get('resident_name', rental_data.get('name', 'N/A')), '', '']
            ]
        else:
            renter_data = [
                ['Type:', 'Non-Resident (N)', 'Name:', rental_data.get('name', 'N/A')],
                ['Address:', rental_data.get('address', 'N/A'), '', ''],
                ['Email:', rental_data.get('email', 'N/A'), 'Phone:', rental_data.get('phone', 'N/A')]
            ]
        
        renter_table = Table(renter_data, colWidths=[1.5*inch, 2.5*inch, 1*inch, 2*inch])
        renter_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('BACKGROUND', (2, 0), (2, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
        ]))
        
        story.append(renter_table)
        story.append(Spacer(1, 12))
        
        # Notes (if any)
        if rental_data.get('notes'):
            story.append(Paragraph("Notes", heading_style))
            story.append(Paragraph(rental_data.get('notes'), normal_style))
            story.append(Spacer(1, 12))
        
        # Terms and Conditions
        story.append(Paragraph("Terms and Conditions", heading_style))
        
        terms = [
            "1. RV rental is available to residents and approved non-residents.",
            "2. Maximum rental period is 14 days.",
            "3. All vehicles must be properly licensed and insured.",
            "4. Assigned stall number must be used - no parking in other stalls.",
            "5. Quiet hours are from 10:00 PM to 8:00 AM.",
            "6. No permanent installations or modifications to stalls.",
            "7. Renters are responsible for cleaning up after their stay.",
            "8. Any damage to stall or common areas must be reported immediately.",
            "9. Violation of terms may result in immediate termination of rental.",
            "10. Rental rates are subject to change with 30 days notice."
        ]
        
        for term in terms:
            story.append(Paragraph(term, normal_style))
        
        story.append(Spacer(1, 20))
        
        # Signature Section
        story.append(Paragraph("Signatures", heading_style))
        
        signature_data = [
            ['Renter Signature:', '_________________________', 'Date:', '_________________'],
            ['Print Name:', '_________________________', '', ''],
            ['', '', '', ''],
            ['Property Manager:', '_________________________', 'Date:', '_________________'],
            ['Print Name:', '_________________________', '', ''],
        ]
        
        sig_table = Table(signature_data, colWidths=[1.8*inch, 2.2*inch, 0.8*inch, 1.2*inch])
        sig_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
        ]))
        
        story.append(sig_table)
        story.append(Spacer(1, 12))
        
        # Footer
        footer_text = f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')} | Avondale Strata Portal"
        story.append(Paragraph(footer_text, ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            alignment=TA_CENTER,
            textColor=colors.grey
        )))
        
        # Build PDF
        doc.build(story)
        
        return output_filename
        
    except Exception as e:
        print(f"Error generating merged PDF: {str(e)}")
        return None

def process_pdf_rental_merge(pdf_path, rental_id=None, output_path=None):
    """
    Main function to process a PDF rental form and merge with database data
    """
    print(f"Processing PDF: {pdf_path}")
    
    # Extract data from PDF
    extracted_data = extract_rental_data_from_pdf(pdf_path)
    if not extracted_data:
        print("Failed to extract data from PDF")
        return None
    
    print("Extracted data from PDF:")
    for key, value in extracted_data.items():
        print(f"  {key}: {value}")
    
    # Get database data (if rental_id provided)
    db_data = None
    if rental_id:
        # This would normally query your database
        # For now, we'll simulate with a placeholder
        print(f"Would query database for rental ID: {rental_id}")
        # db_data = get_rental_from_database(rental_id)
    
    # Merge data
    merged_data = merge_with_database_data(extracted_data, db_data)
    
    print("\nMerged data:")
    for key, value in merged_data.items():
        print(f"  {key}: {value}")
    
    # Generate new PDF
    output_file = generate_rv_rental_form(merged_data, output_path)
    
    if output_file:
        print(f"\nGenerated merged rental form: {output_file}")
        return output_file
    else:
        print("Failed to generate merged rental form")
        return None

if __name__ == "__main__":
    # Example usage
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python pdf_rental_merger.py <pdf_path> [rental_id] [output_path]")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    rental_id = sys.argv[2] if len(sys.argv) > 2 else None
    output_path = sys.argv[3] if len(sys.argv) > 3 else None
    
    if not os.path.exists(pdf_path):
        print(f"PDF file not found: {pdf_path}")
        sys.exit(1)
    
    result = process_pdf_rental_merge(pdf_path, rental_id, output_path)
    if result:
        print(f"Success! Generated: {result}")
    else:
        print("Failed to process PDF rental merge")
        sys.exit(1)


