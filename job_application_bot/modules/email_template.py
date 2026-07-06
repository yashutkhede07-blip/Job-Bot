"""
Email Template module for the Job Application Automation System.
Generates professional subject lines and both plain text and HTML bodies.
Uses full job/company data from the database for personalised content.
"""

from typing import Dict, Optional


def generate_email(
    recruiter_name: str,
    job_title: str = "Java Developer Contract",
    company_name: str = "",
    location: Optional[str] = None,
    remote_type: Optional[str] = None,
    experience: Optional[str] = None,
    job_url: Optional[str] = None,
) -> Dict[str, str]:
    """
    Composes a personalised job application email using all available job details.

    Args:
        recruiter_name:  The recruiter's full name.
        job_title:       Title of the job position.
        company_name:    Name of the hiring company.
        location:        Job location (e.g. "London", "New York").
        remote_type:     Work arrangement ("Remote", "Hybrid", "Onsite").
        experience:      Required experience level (e.g. "Senior", "Mid-Level").
        job_url:         Direct link to the job posting.

    Returns:
        Dict[str, str]: Keys — 'subject', 'body_text', 'body_html'.
    """
    recruiter   = recruiter_name.strip() if recruiter_name else "Hiring Manager"
    title       = job_title.strip() if job_title else "Java Developer Contract"
    company     = company_name.strip() if company_name else ""

    # Build contextual detail lines only when data is available
    loc_line        = f"Location:      {location}" if location else ""
    remote_line     = f"Work Type:     {remote_type}" if remote_type else ""
    exp_line        = f"Experience:    {experience}" if experience else ""
    detail_lines    = "\n".join(filter(None, [loc_line, remote_line, exp_line]))

    company_suffix  = f" at {company}" if company else ""

    # ── Subject ──────────────────────────────────────────────────────────────
    subject = f"Application for {title} Position{company_suffix}"

    # ── Plain text body ───────────────────────────────────────────────────────
    job_ref_block = ""
    if detail_lines:
        job_ref_block = f"\n\nJob Details:\n{detail_lines}"

    url_line = f"\n\nJob Posting: {job_url}" if job_url else ""

    body_text = (
        f"Dear {recruiter},\n\n"
        f"I recently came across your job posting for the {title} position"
        f"{company_suffix}.{job_ref_block}\n\n"
        f"I believe my technical background aligns well with the role, "
        f"and I am confident I can contribute meaningfully to your team.\n\n"
        f"Please find my resume attached for your review.{url_line}\n\n"
        f"Thank you for your time and consideration.\n\n"
        f"Kind Regards,\n"
        f"Yash"
    )

    # ── HTML body ─────────────────────────────────────────────────────────────
    def _tag_row(label: str, value: Optional[str]) -> str:
        """Returns an HTML table row only when value is non-empty."""
        if not value:
            return ""
        return (
            f'<tr><td class="meta-label">{label}</td>'
            f'<td class="meta-value">{value}</td></tr>'
        )

    detail_table_rows = "".join([
        _tag_row("Company",    company or None),
        _tag_row("Location",   location),
        _tag_row("Work Type",  remote_type),
        _tag_row("Experience", experience),
    ])

    detail_table_html = ""
    if detail_table_rows:
        detail_table_html = f"""
        <table class="meta-table">
            {detail_table_rows}
        </table>"""

    url_html = ""
    if job_url:
        url_html = (
            f'<p class="job-link-para">'
            f'<a href="{job_url}" class="job-link" target="_blank">'
            f'&#128279; View Full Job Posting</a></p>'
        )

    body_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            color: #2c3e50;
            line-height: 1.6;
            margin: 0;
            padding: 0;
            background-color: #f4f6f9;
        }}
        .email-wrapper {{
            max-width: 620px;
            margin: 30px auto;
            background: #ffffff;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        }}
        .email-header {{
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
            padding: 28px 32px;
        }}
        .email-header h2 {{
            margin: 0;
            color: #ffffff;
            font-size: 20px;
            font-weight: 700;
            letter-spacing: -0.3px;
        }}
        .email-header p {{
            margin: 4px 0 0 0;
            color: rgba(255,255,255,0.75);
            font-size: 13px;
        }}
        .email-body {{
            padding: 28px 32px;
            font-size: 15px;
            color: #374151;
        }}
        .role-highlight {{
            color: #4f46e5;
            font-weight: 600;
        }}
        .meta-table {{
            margin: 18px 0;
            border-collapse: collapse;
            width: 100%;
        }}
        .meta-table td {{
            padding: 7px 12px;
            font-size: 13px;
        }}
        .meta-label {{
            background: #f3f4f6;
            color: #6b7280;
            font-weight: 600;
            text-transform: uppercase;
            font-size: 11px;
            letter-spacing: 0.5px;
            border-radius: 4px 0 0 4px;
            width: 110px;
        }}
        .meta-value {{
            background: #f9fafb;
            color: #111827;
            font-weight: 500;
            border-radius: 0 4px 4px 0;
        }}
        .job-link-para {{
            margin: 20px 0;
        }}
        .job-link {{
            display: inline-block;
            background: #4f46e5;
            color: #ffffff !important;
            padding: 10px 20px;
            border-radius: 6px;
            text-decoration: none;
            font-size: 13px;
            font-weight: 600;
        }}
        .email-footer {{
            padding: 20px 32px 28px;
            border-top: 1px solid #e5e7eb;
            font-size: 15px;
            color: #374151;
        }}
        .signature-name {{
            font-weight: 700;
            color: #111827;
            font-size: 16px;
        }}
    </style>
</head>
<body>
    <div class="email-wrapper">
        <div class="email-header">
            <h2>Job Application — {title}</h2>
            <p>AutoJob Apply &middot; Automated Application Assistant</p>
        </div>
        <div class="email-body">
            <p>Dear <strong>{recruiter}</strong>,</p>

            <p>I recently came across your job posting for the
               <span class="role-highlight">{title}</span> position{company_suffix}
               and I am excited to apply.</p>
            {detail_table_html}
            <p>I believe my technical background aligns well with this role,
               and I am confident I can add meaningful value to your team.</p>

            <p>Please find my <strong>resume attached</strong> to this email
               for your review.</p>
            {url_html}
            <p>Thank you for your time and consideration.</p>
        </div>
        <div class="email-footer">
            <p>Kind Regards,</p>
            <p class="signature-name">Yash</p>
        </div>
    </div>
</body>
</html>
"""

    return {
        "subject":    subject,
        "body_text":  body_text,
        "body_html":  body_html,
    }
