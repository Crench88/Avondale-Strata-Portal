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
            # Add the term text as a paragraph
            term_para = Paragraph(term, normal_style)
            story.append(term_para)
            
            # Small space between terms
            story.append(Spacer(1, 2))
        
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
            y_position -= 12  # Space between terms
        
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


def generate_clubhouse_revenue_report_pdf(year, months, year_totals, default_fee, output_path):
    """Write a print-ready clubhouse booking and revenue PDF for the calendar year."""
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import KeepTogether, HRFlowable

    pine = colors.HexColor('#1a4a46')
    sand = colors.HexColor('#f3efe6')
    cream = colors.HexColor('#faf8f4')
    ink = colors.HexColor('#2a2723')
    stone = colors.HexColor('#6e6860')
    line = colors.HexColor('#e4ddd2')
    moss = colors.HexColor('#3d7a5a')

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ReportTitle', parent=styles['Heading1'],
        fontSize=16, textColor=pine, alignment=TA_CENTER, spaceAfter=2, leading=20,
    )
    subtitle_style = ParagraphStyle(
        'ReportSubtitle', parent=styles['Normal'],
        fontSize=10, textColor=stone, alignment=TA_CENTER, spaceAfter=10, leading=13,
    )
    section_style = ParagraphStyle(
        'ReportSection', parent=styles['Heading2'],
        fontSize=11, textColor=pine, spaceBefore=10, spaceAfter=6, leading=14,
    )
    cell_style = ParagraphStyle(
        'ReportCell', parent=styles['Normal'],
        fontSize=7.5, textColor=ink, leading=9,
    )
    muted_style = ParagraphStyle(
        'ReportMuted', parent=styles['Normal'],
        fontSize=7, textColor=stone, leading=9,
    )
    footer_style = ParagraphStyle(
        'ReportFooter', parent=styles['Normal'],
        fontSize=8, textColor=stone, alignment=TA_CENTER,
    )

    def money(value):
        return f"${float(value or 0):,.2f}"

    def status_label(status):
        return (status or '').replace('_', ' ').title()

    story = []
    story.append(Paragraph("Avondale Strata Portal", subtitle_style))
    story.append(Paragraph(f"Clubhouse Booking &amp; Revenue Report — {year}", title_style))
    story.append(Paragraph(
        f"Calendar year ending December 31, {year} &nbsp;·&nbsp; Standard rental fee {money(default_fee)}",
        subtitle_style,
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=pine, spaceAfter=10))

    summary = [[
        Paragraph(f"<b>Approved revenue</b><br/>{money(year_totals['revenue'])}<br/><font size='7' color='#6e6860'>{year_totals['approved']} approved</font>", cell_style),
        Paragraph(f"<b>Pending (not counted)</b><br/>{money(year_totals['pending_revenue'])}<br/><font size='7' color='#6e6860'>{year_totals['pending']} pending</font>", cell_style),
        Paragraph(f"<b>Bookings this year</b><br/>{year_totals['bookings']}<br/><font size='7' color='#6e6860'>{year_totals['cancelled']} cancelled · {year_totals['rejected']} rejected</font>", cell_style),
        Paragraph(f"<b>Hours / guests</b><br/>{year_totals['hours']} hrs<br/><font size='7' color='#6e6860'>{year_totals['guests']} expected guests</font>", cell_style),
    ]]
    summary_table = Table(summary, colWidths=[2.35*inch, 2.35*inch, 2.35*inch, 2.35*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), sand),
        ('BOX', (0, 0), (-1, -1), 0.6, pine),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, line),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(summary_table)

    story.append(Paragraph(f"Monthly summary — {year}", section_style))
    month_header = ['Month', 'Bookings', 'Approved', 'Pending', 'Hours', 'Guests', 'Revenue']
    month_rows = [month_header]
    for month in months:
        totals = month['totals']
        month_rows.append([
            month['name'],
            str(totals['bookings']),
            str(totals['approved']),
            str(totals['pending']),
            str(totals['hours']),
            str(totals['guests']),
            money(totals['revenue']),
        ])
    month_rows.append([
        f"Year total (to Dec 31, {year})",
        str(year_totals['bookings']),
        str(year_totals['approved']),
        str(year_totals['pending']),
        str(year_totals['hours']),
        str(year_totals['guests']),
        money(year_totals['revenue']),
    ])
    month_table = Table(month_rows, colWidths=[2.2*inch, 1.1*inch, 1.1*inch, 1.1*inch, 1.0*inch, 1.0*inch, 1.9*inch])
    month_style = [
        ('BACKGROUND', (0, 0), (-1, 0), pine),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('BACKGROUND', (0, -1), (-1, -1), pine),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.4, line),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]
    for i in range(1, len(month_rows) - 1):
        if i % 2 == 0:
            month_style.append(('BACKGROUND', (0, i), (-1, i), cream))
    month_table.setStyle(TableStyle(month_style))
    story.append(month_table)

    detail_widths = [1.15*inch, 0.7*inch, 0.5*inch, 1.7*inch, 1.7*inch, 0.7*inch, 0.6*inch, 0.85*inch, 0.9*inch]
    for month in months:
        blocks = [
            Paragraph(f"{month['name']} {year}", section_style),
        ]
        if not month['bookings']:
            blocks.append(Paragraph("No clubhouse bookings this month.", muted_style))
        else:
            rows = [[
                'Date', 'Time', 'Hrs', 'Event', 'Booked by', 'Unit', 'Guests', 'Status', 'Fee'
            ]]
            for row in month['bookings']:
                booking = row['booking']
                event_bits = [booking.event_type.replace('_', ' ').title()]
                if booking.event_description:
                    event_bits.append(f"<font color='#6e6860'>{booking.event_description[:70]}{'…' if len(booking.event_description) > 70 else ''}</font>")
                fee_note = ''
                if booking.status == 'pending':
                    fee_note = "<br/><font size='6' color='#6e6860'>Not counted yet</font>"
                elif booking.status in ('cancelled', 'rejected'):
                    fee_note = "<br/><font size='6' color='#6e6860'>Excluded</font>"
                rows.append([
                    booking.event_date.strftime('%b %d, %Y'),
                    booking.start_time,
                    str(booking.duration or 0),
                    Paragraph('<br/>'.join(event_bits), cell_style),
                    Paragraph(row['name'], cell_style),
                    row['unit'] or '—',
                    str(booking.expected_guests or 0),
                    status_label(booking.status),
                    Paragraph(money(row['fee']) + fee_note, cell_style),
                ])
            totals = month['totals']
            rows.append([
                f"{month['name']} total",
                '',
                str(totals['hours']),
                '',
                '',
                '',
                str(totals['guests']),
                f"{totals['approved']} approved",
                money(totals['revenue']),
            ])
            detail = Table(rows, colWidths=detail_widths, repeatRows=1)
            detail_style = [
                ('BACKGROUND', (0, 0), (-1, 0), pine),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7.5),
                ('ALIGN', (2, 1), (2, -1), 'CENTER'),
                ('ALIGN', (6, 0), (-1, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('GRID', (0, 0), (-1, -1), 0.35, line),
                ('BACKGROUND', (0, -1), (-1, -1), sand),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ]
            for i in range(1, len(rows) - 1):
                if i % 2 == 0:
                    detail_style.append(('BACKGROUND', (0, i), (-1, i), cream))
            detail.setStyle(TableStyle(detail_style))
            blocks.append(detail)
        story.append(KeepTogether(blocks))

    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=0.5, color=line, spaceBefore=4, spaceAfter=6))
    story.append(Paragraph(
        f"Prepared {datetime.now().strftime('%B %d, %Y at %I:%M %p')} · Approved bookings count as revenue · Avondale Strata Portal",
        footer_style,
    ))

    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(letter),
        leftMargin=0.5*inch,
        rightMargin=0.5*inch,
        topMargin=0.45*inch,
        bottomMargin=0.45*inch,
        title=f"Clubhouse Booking & Revenue Report {year}",
        author="Avondale Strata Portal",
    )
    doc.build(story)
    return output_path


def generate_maintenance_yearly_report_pdf(year, months, year_totals, output_path):
    """Write a print-ready maintenance history PDF for the calendar year."""
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import KeepTogether, HRFlowable

    pine = colors.HexColor('#1a4a46')
    sand = colors.HexColor('#f3efe6')
    cream = colors.HexColor('#faf8f4')
    ink = colors.HexColor('#2a2723')
    stone = colors.HexColor('#6e6860')
    line = colors.HexColor('#e4ddd2')

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'MaintTitle', parent=styles['Heading1'],
        fontSize=16, textColor=pine, alignment=TA_CENTER, spaceAfter=2, leading=20,
    )
    subtitle_style = ParagraphStyle(
        'MaintSubtitle', parent=styles['Normal'],
        fontSize=10, textColor=stone, alignment=TA_CENTER, spaceAfter=10, leading=13,
    )
    section_style = ParagraphStyle(
        'MaintSection', parent=styles['Heading2'],
        fontSize=11, textColor=pine, spaceBefore=10, spaceAfter=6, leading=14,
    )
    cell_style = ParagraphStyle(
        'MaintCell', parent=styles['Normal'],
        fontSize=7.5, textColor=ink, leading=9,
    )
    muted_style = ParagraphStyle(
        'MaintMuted', parent=styles['Normal'],
        fontSize=7, textColor=stone, leading=9,
    )
    footer_style = ParagraphStyle(
        'MaintFooter', parent=styles['Normal'],
        fontSize=8, textColor=stone, alignment=TA_CENTER,
    )

    def money(value, blank_if_none=False):
        if blank_if_none and value is None:
            return ''
        return f"${float(value or 0):,.2f}"

    def status_label(status):
        return (status or 'new').replace('_', ' ').title()

    story = []
    story.append(Paragraph("Avondale Strata Portal", subtitle_style))
    story.append(Paragraph(f"Maintenance History Report — {year}", title_style))
    story.append(Paragraph(f"Calendar year ending December 31, {year}", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=pine, spaceAfter=10))

    summary = [[
        Paragraph(f"<b>New / open</b><br/>{year_totals['new']}", cell_style),
        Paragraph(f"<b>In progress</b><br/>{year_totals['in_progress']}", cell_style),
        Paragraph(f"<b>Completed</b><br/>{year_totals['completed']}", cell_style),
        Paragraph(f"<b>Total jobs</b><br/>{year_totals['jobs']}<br/><font size='7' color='#6e6860'>Actual {money(year_totals.get('actual_cost'))} · Est. {money(year_totals['cost'])}</font>", cell_style),
    ]]
    summary_table = Table(summary, colWidths=[2.35*inch, 2.35*inch, 2.35*inch, 2.35*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), sand),
        ('BOX', (0, 0), (-1, -1), 0.6, pine),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, line),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(summary_table)

    story.append(Paragraph(f"Monthly summary — {year}", section_style))
    month_rows = [['Month', 'Jobs', 'New', 'In progress', 'Completed', 'Estimated Cost', 'Actual Cost']]
    for month in months:
        totals = month['totals']
        month_rows.append([
            month['name'],
            str(totals['jobs']),
            str(totals['new']),
            str(totals['in_progress']),
            str(totals['completed']),
            money(totals['cost']),
            money(totals.get('actual_cost')),
        ])
    month_rows.append([
        f"Year total (to Dec 31, {year})",
        str(year_totals['jobs']),
        str(year_totals['new']),
        str(year_totals['in_progress']),
        str(year_totals['completed']),
        money(year_totals['cost']),
        money(year_totals.get('actual_cost')),
    ])
    month_table = Table(month_rows, colWidths=[1.9*inch, 0.85*inch, 0.85*inch, 1.2*inch, 1.15*inch, 1.55*inch, 1.5*inch])
    month_style = [
        ('BACKGROUND', (0, 0), (-1, 0), pine),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('BACKGROUND', (0, -1), (-1, -1), pine),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.4, line),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]
    for i in range(1, len(month_rows) - 1):
        if i % 2 == 0:
            month_style.append(('BACKGROUND', (0, i), (-1, i), cream))
    month_table.setStyle(TableStyle(month_style))
    story.append(month_table)

    detail_widths = [0.45*inch, 0.9*inch, 0.95*inch, 2.05*inch, 1.15*inch, 0.7*inch, 0.8*inch, 0.85*inch, 1.15*inch, 1.1*inch]
    for month in months:
        blocks = [Paragraph(f"{month['name']} {year}", section_style)]
        if not month['jobs']:
            blocks.append(Paragraph("No maintenance records this month.", muted_style))
        else:
            rows = [['ID', 'Reported', 'Area', 'Description', 'Reported by', 'Priority', 'Status', 'Completed', 'Estimated Cost', 'Actual Cost']]
            for row in month['jobs']:
                log = row['log']
                completed = log.completed_at.strftime('%b %d, %Y') if log.completed_at else '—'
                rows.append([
                    f"#{log.id}",
                    log.reported_at.strftime('%b %d, %Y') if log.reported_at else '—',
                    (log.area or '').replace('_', ' ').title(),
                    Paragraph((log.description or '')[:140] + ('…' if log.description and len(log.description) > 140 else ''), cell_style),
                    Paragraph(row['reporter'], cell_style),
                    (log.priority or 'medium').title(),
                    status_label(log.status),
                    completed,
                    money(row.get('cost'), blank_if_none=True),
                    money(row.get('actual_cost'), blank_if_none=True),
                ])
            totals = month['totals']
            rows.append([
                f"{month['name']} total",
                '',
                '',
                f"{totals['new']} new · {totals['in_progress']} in progress · {totals['completed']} completed",
                '',
                '',
                str(totals['jobs']),
                '',
                money(totals['cost']),
                money(totals.get('actual_cost')),
            ])
            detail = Table(rows, colWidths=detail_widths, repeatRows=1)
            detail_style = [
                ('BACKGROUND', (0, 0), (-1, 0), pine),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7.5),
                ('ALIGN', (8, 0), (9, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('GRID', (0, 0), (-1, -1), 0.35, line),
                ('BACKGROUND', (0, -1), (-1, -1), sand),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('SPAN', (0, -1), (2, -1)),
                ('SPAN', (3, -1), (5, -1)),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ]
            for i in range(1, len(rows) - 1):
                if i % 2 == 0:
                    detail_style.append(('BACKGROUND', (0, i), (-1, i), cream))
            detail.setStyle(TableStyle(detail_style))
            blocks.append(detail)
        story.append(KeepTogether(blocks))

    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=0.5, color=line, spaceBefore=4, spaceAfter=6))
    story.append(Paragraph(
        f"Prepared {datetime.now().strftime('%B %d, %Y at %I:%M %p')} · Jobs grouped by the month they were reported · Avondale Strata Portal",
        footer_style,
    ))

    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(letter),
        leftMargin=0.45*inch,
        rightMargin=0.45*inch,
        topMargin=0.45*inch,
        bottomMargin=0.45*inch,
        title=f"Maintenance History Report {year}",
        author="Avondale Strata Portal",
    )
    doc.build(story)
    return output_path


def generate_revenue_vs_cost_report_pdf(year, months, year_totals, output_path):
    """Write a print-ready yearly revenue versus cost PDF."""
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import HRFlowable

    pine = colors.HexColor('#1a4a46')
    sand = colors.HexColor('#f3efe6')
    cream = colors.HexColor('#faf8f4')
    ink = colors.HexColor('#2a2723')
    stone = colors.HexColor('#6e6860')
    line = colors.HexColor('#e4ddd2')

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'RvCTitle', parent=styles['Heading1'],
        fontSize=16, textColor=pine, alignment=TA_CENTER, spaceAfter=2, leading=20,
    )
    subtitle_style = ParagraphStyle(
        'RvCSubtitle', parent=styles['Normal'],
        fontSize=10, textColor=stone, alignment=TA_CENTER, spaceAfter=10, leading=13,
    )
    section_style = ParagraphStyle(
        'RvCSection', parent=styles['Heading2'],
        fontSize=11, textColor=pine, spaceBefore=10, spaceAfter=6, leading=14,
    )
    cell_style = ParagraphStyle(
        'RvCCell', parent=styles['Normal'],
        fontSize=8, textColor=ink, leading=10,
    )
    footer_style = ParagraphStyle(
        'RvCFooter', parent=styles['Normal'],
        fontSize=8, textColor=stone, alignment=TA_CENTER,
    )

    def money(value):
        return f"${float(value or 0):,.2f}"

    story = []
    story.append(Paragraph("Avondale Strata Portal", subtitle_style))
    story.append(Paragraph(f"Revenue vs Cost Report — {year}", title_style))
    story.append(Paragraph(f"Calendar year ending December 31, {year}", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=pine, spaceAfter=10))

    summary = [[
        Paragraph(f"<b>Clubhouse revenue</b><br/>{money(year_totals['revenue'])}<br/><font size='7' color='#6e6860'>{year_totals['approved_bookings']} approved bookings</font>", cell_style),
        Paragraph(f"<b>Maintenance actual cost</b><br/>{money(year_totals['actual_cost'])}<br/><font size='7' color='#6e6860'>{year_totals['jobs']} jobs · Est. {money(year_totals['estimated_cost'])}</font>", cell_style),
        Paragraph(f"<b>Net (revenue − actual)</b><br/>{money(year_totals['net'])}", cell_style),
        Paragraph(f"<b>Pending revenue</b><br/>{money(year_totals['pending_revenue'])}<br/><font size='7' color='#6e6860'>Not included until approved</font>", cell_style),
    ]]
    summary_table = Table(summary, colWidths=[2.45*inch, 2.45*inch, 2.3*inch, 2.3*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), sand),
        ('BOX', (0, 0), (-1, -1), 0.6, pine),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, line),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(summary_table)

    story.append(Paragraph(f"Monthly comparison — {year}", section_style))
    rows = [['Month', 'Approved', 'Clubhouse Revenue', 'Jobs', 'Estimated Cost', 'Actual Cost', 'Net']]
    for month in months:
        rows.append([
            month['name'],
            str(month['approved_bookings']),
            money(month['revenue']),
            str(month['jobs']),
            money(month['estimated_cost']),
            money(month['actual_cost']),
            money(month['net']),
        ])
    rows.append([
        f"Year total (to Dec 31, {year})",
        str(year_totals['approved_bookings']),
        money(year_totals['revenue']),
        str(year_totals['jobs']),
        money(year_totals['estimated_cost']),
        money(year_totals['actual_cost']),
        money(year_totals['net']),
    ])
    table = Table(rows, colWidths=[1.7*inch, 1.0*inch, 1.7*inch, 0.8*inch, 1.55*inch, 1.4*inch, 1.35*inch])
    table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), pine),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('BACKGROUND', (0, -1), (-1, -1), pine),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.white),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.4, line),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]
    for i in range(1, len(rows) - 1):
        if i % 2 == 0:
            table_style.append(('BACKGROUND', (0, i), (-1, i), cream))
    table.setStyle(TableStyle(table_style))
    story.append(table)

    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=0.5, color=line, spaceBefore=4, spaceAfter=6))
    story.append(Paragraph(
        f"Prepared {datetime.now().strftime('%B %d, %Y at %I:%M %p')} · Revenue from approved clubhouse bookings · Cost from maintenance actual cost · Avondale Strata Portal",
        footer_style,
    ))

    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(letter),
        leftMargin=0.5*inch,
        rightMargin=0.5*inch,
        topMargin=0.45*inch,
        bottomMargin=0.45*inch,
        title=f"Revenue vs Cost Report {year}",
        author="Avondale Strata Portal",
    )
    doc.build(story)
    return output_path

