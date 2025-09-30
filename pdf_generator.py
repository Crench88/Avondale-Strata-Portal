#!/usr/bin/env python3
"""
PDF generation utilities for clubhouse rental agreements
"""

import os
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

def generate_clubhouse_rental_agreement(booking, user, renter_info=None, terms=None):
    """
    Generate a clubhouse rental agreement PDF for the given booking
    """
    try:
        # Create filename with booking details
        date_str = booking.event_date.strftime('%Y%m%d')
        time_str = booking.start_time.replace(':', '')
        filename = f"clubhouse_rental_{booking.id}_{date_str}_{time_str}.pdf"
        
        # Get the actual renter information
        renter_name = "Unknown"
        renter_unit = "N/A"
        renter_phone = ""
        renter_email = ""
        
        if renter_info:
            # Use provided renter information
            renter_name = renter_info.get('name', 'Unknown')
            renter_unit = renter_info.get('unit_number', 'N/A')
            renter_phone = renter_info.get('phone', '')
            renter_email = renter_info.get('email', '')
        elif booking.booked_by < 0:
            # Contact table resident - fallback if no info provided
            renter_name = "Contact Resident"
            renter_unit = "N/A"
            renter_phone = ""
            renter_email = ""
        else:
            # User table resident
            if booking.booker:
                renter_name = f"{booking.booker.first_name} {booking.booker.last_name}"
                renter_unit = booking.booker.unit_number or "N/A"
                renter_phone = booking.booker.phone or ""
                renter_email = booking.booker.email or ""
        
        # Create the PDF with smaller margins for single page
        doc = SimpleDocTemplate(filename, pagesize=letter,
                              leftMargin=0.4*inch, rightMargin=0.4*inch,
                              topMargin=0.4*inch, bottomMargin=0.4*inch)
        story = []
        
        # Get styles - optimized for single page
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=14,
            spaceAfter=8,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=10,
            spaceAfter=4,
            spaceBefore=6,
            textColor=colors.darkblue
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=8,
            spaceAfter=1,
            leading=9
        )
        
        # Title
        story.append(Paragraph("CLUBHOUSE RENTAL AGREEMENT", title_style))
        story.append(Spacer(1, 8))
        
        # Agreement Details
        story.append(Paragraph("Rental Agreement Details", heading_style))
        
        # Create compact table for booking details
        booking_data = [
            ['Booking ID:', f"#{booking.id}", 'Event Date:', booking.event_date.strftime('%B %d, %Y')],
            ['Renter Name:', renter_name, 'Start Time:', booking.start_time],
            ['Unit Number:', renter_unit, 'Duration:', f"{booking.duration} hour{'s' if booking.duration > 1 else ''}"],
            ['Phone:', renter_phone or 'N/A', 'Event Type:', booking.event_type.title()],
            ['Email:', renter_email or 'N/A', 'Guests:', str(booking.expected_guests)],
            ['Status:', booking.status.title(), 'Booked:', booking.created_at.strftime('%m/%d/%Y %I:%M %p')]
        ]
        
        # Create compact table
        table = Table(booking_data, colWidths=[1.2*inch, 2*inch, 1.2*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('BACKGROUND', (2, 0), (2, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTNAME', (3, 0), (3, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
        ]))
        
        story.append(table)
        story.append(Spacer(1, 4))
        
        # Event Description - inline
        story.append(Paragraph(f"<b>Event Description:</b> {booking.event_description}", normal_style))
        story.append(Spacer(1, 6))
        
        # Rental Cost and Deposit
        story.append(Paragraph("Rental Cost & Deposit", heading_style))
        
        cost_data = [
            ['Rental Cost:', '$50.00 per day (minimum charge regardless of duration)'],
            ['Clubhouse Deposit:', '$100.00 (refundable upon satisfactory inspection)'],
            ['Total Due:', '$150.00'],
            ['Payment Terms:', 'Due upon booking confirmation']
        ]
        
        cost_table = Table(cost_data, colWidths=[2*inch, 4*inch])
        cost_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
        ]))
        
        story.append(cost_table)
        story.append(Spacer(1, 6))
        
        # Terms and Conditions
        story.append(Paragraph("Terms and Conditions", heading_style))
        
        # Use provided terms or fallback to default terms
        if not terms:
            terms = [
                "1. The clubhouse is available for use by residents only.",
                "2. Maximum capacity is 50 people.",
                "3. Maximum rental duration is 4 hours.",
                "4. 24-hour advance notice is required for all bookings.",
                "5. The renter is responsible for cleaning up after the event.",
                "6. No loud music after 9:00 PM.",
                "7. No smoking or alcohol without proper permits.",
                "8. Any damage must be reported immediately.",
                "9. The renter is responsible for the conduct of all guests.",
                "10. The strata council reserves the right to cancel bookings for violations of these terms.",
                "11. PARKING: All guests must park in designated visitor parking areas only. No parking is permitted in resident parking spaces, fire lanes, or blocking access roads. Violation of parking rules may result in immediate termination of the rental agreement.",
                "12. The renter acknowledges that they have read and understood all terms and conditions and agree to comply with all strata bylaws and rules."
            ]
        
        for i, term in enumerate(terms, 1):
            # Create a more flexible layout for each term
            # First, add the term text as a paragraph
            term_para = Paragraph(term, normal_style)
            story.append(term_para)
            
            # Then add the initials line below, right-aligned
            initials_para = Paragraph(f"<para align='right'><b>Initials: ________</b></para>", normal_style)
            story.append(initials_para)
            
            # No space between terms - completely eliminate spacing
        
        story.append(Spacer(1, 8))
        
        # Signature Section
        story.append(Paragraph("Signatures", heading_style))
        
        signature_data = [
            ['Renter Signature:', '_________________________', 'Date:', '_________________'],
            ['Print Name:', '_________________________', '', ''],
            ['', '', '', ''],
            ['Strata Council Rep:', '_________________________', 'Date:', '_________________'],
            ['Print Name:', '_________________________', '', ''],
        ]
        
        sig_table = Table(signature_data, colWidths=[1.8*inch, 2.2*inch, 0.8*inch, 1.2*inch])
        sig_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
        ]))
        
        story.append(sig_table)
        story.append(Spacer(1, 8))
        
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
        
        return filename
        
    except Exception as e:
        print(f"Error generating PDF: {str(e)}")
        return None

def generate_simple_rental_form(booking, user, renter_info=None, terms=None):
    """
    Generate a simple rental form using the existing PDF template
    This is a fallback method that creates a new PDF with the same information
    """
    try:
        filename = f"clubhouse_rental_{booking.id}_{booking.event_date.strftime('%Y%m%d')}.pdf"
        
        # Get the actual renter information
        renter_name = "Unknown"
        renter_unit = "N/A"
        renter_phone = ""
        renter_email = ""
        
        if renter_info:
            # Use provided renter information
            renter_name = renter_info.get('name', 'Unknown')
            renter_unit = renter_info.get('unit_number', 'N/A')
            renter_phone = renter_info.get('phone', '')
            renter_email = renter_info.get('email', '')
        elif booking.booked_by < 0:
            # Contact table resident - fallback if no info provided
            renter_name = "Contact Resident"
            renter_unit = "N/A"
            renter_phone = ""
            renter_email = ""
        else:
            # User table resident
            if booking.booker:
                renter_name = f"{booking.booker.first_name} {booking.booker.last_name}"
                renter_unit = booking.booker.unit_number or "N/A"
                renter_phone = booking.booker.phone or ""
                renter_email = booking.booker.email or ""
        
        # Create a simple PDF with booking information
        c = canvas.Canvas(filename, pagesize=letter)
        width, height = letter
        
        # Title - smaller and closer to top
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(width/2, height - 30, "CLUBHOUSE RENTAL AGREEMENT")
        
        # Line separator
        c.line(50, height - 45, width - 50, height - 45)
        
        # Booking details - more compact
        y_position = height - 65
        c.setFont("Helvetica-Bold", 10)
        c.drawString(50, y_position, "Rental Details:")
        y_position -= 20
        
        c.setFont("Helvetica", 8)
        details = [
            f"Booking ID: #{booking.id}",
            f"Renter: {renter_name}",
            f"Unit: {renter_unit}",
            f"Date: {booking.event_date.strftime('%B %d, %Y')}",
            f"Time: {booking.start_time}",
            f"Duration: {booking.duration} hour{'s' if booking.duration > 1 else ''}",
            f"Event: {booking.event_type.title()}",
            f"Guests: {booking.expected_guests}",
            f"Status: {booking.status.title()}"
        ]
        
        for detail in details:
            c.drawString(70, y_position, detail)
            y_position -= 15
        
        # Event description
        y_position -= 10
        c.setFont("Helvetica-Bold", 9)
        c.drawString(50, y_position, "Event Description:")
        y_position -= 15
        
        c.setFont("Helvetica", 8)
        # Split long descriptions into multiple lines
        description = booking.event_description
        words = description.split()
        lines = []
        current_line = ""
        
        for word in words:
            if len(current_line + " " + word) < 80:
                current_line += " " + word if current_line else word
            else:
                lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)
        
        for line in lines[:8]:  # Limit to 8 lines
            c.drawString(70, y_position, line)
            y_position -= 12
        
        # Rental Cost and Deposit
        y_position -= 15
        c.setFont("Helvetica-Bold", 9)
        c.drawString(50, y_position, "Rental Cost & Deposit:")
        y_position -= 15
        
        c.setFont("Helvetica", 8)
        cost_details = [
            "Rental Cost: $50.00 per day (minimum charge regardless of duration)",
            "Clubhouse Deposit: $100.00 (refundable upon satisfactory inspection)",
            "Total Due: $150.00",
            "Payment Terms: Due upon booking confirmation"
        ]
        
        for detail in cost_details:
            c.drawString(70, y_position, detail)
            y_position -= 12
        
        # Terms and conditions
        y_position -= 15
        c.setFont("Helvetica-Bold", 9)
        c.drawString(50, y_position, "Terms and Conditions:")
        y_position -= 15
        
        c.setFont("Helvetica", 7)
        
        # Use provided terms or fallback to default terms
        if not terms:
            terms = [
                "• Maximum 50 people capacity",
                "• Maximum 4 hours duration", 
                "• 24-hour advance notice required",
                "• Clean up after event",
                "• No loud music after 9:00 PM",
                "• No smoking or alcohol without permits",
                "• Report damage immediately",
                "• PARKING: Guests must use visitor parking only - no resident spaces",
                "• Renter responsible for all guest conduct and compliance",
                "• Council can cancel for violations"
            ]
        else:
            # Convert terms to simple format if they're from database
            if isinstance(terms, list) and len(terms) > 0 and isinstance(terms[0], str) and not terms[0].startswith('•'):
                terms = [f"• {term.split('. ', 1)[1] if '. ' in term else term}" for term in terms]
        
        for term in terms:
            # Draw the term text
            c.drawString(70, y_position, term)
            y_position -= 5
            
            # Add initials line on a new line, right-aligned
            c.drawString(450, y_position, "Initials: ________")
            y_position -= 5  # Minimal space between terms
        
        # Signature section
        y_position -= 20
        c.setFont("Helvetica-Bold", 9)
        c.drawString(50, y_position, "Signatures:")
        y_position -= 20
        
        c.setFont("Helvetica", 8)
        c.drawString(50, y_position, "Renter Signature: _________________________")
        c.drawString(300, y_position, "Date: _________________")
        y_position -= 12
        c.drawString(50, y_position, "Print Name: _________________________")
        
        y_position -= 20
        c.drawString(50, y_position, "Strata Council Rep:")
        c.drawString(200, y_position, "Signature: _________________________")
        c.drawString(450, y_position, "Date: _________________")
        y_position -= 12
        c.drawString(50, y_position, "Print Name: _________________________")
        
        # Footer
        c.setFont("Helvetica", 8)
        c.drawCentredString(width/2, 50, f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}")
        c.drawCentredString(width/2, 35, "Avondale Strata Portal")
        
        c.save()
        return filename
        
    except Exception as e:
        print(f"Error generating simple PDF: {str(e)}")
        return None
