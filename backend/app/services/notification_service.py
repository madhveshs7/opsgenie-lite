import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from app.schemas.investigation_schema import InvestigationReport
from app.core.config import settings
from app.core.logging import logger


class NotificationService:
    """
    Optional SMTP notification service.
    Only dispatches if SMTP is explicitly configured in settings.
    Never exposes passwords or sensitive credentials.
    Failures are recorded as warnings without invalidating reports.
    """

    @classmethod
    async def send_investigation_report_notification(cls, report: InvestigationReport) -> bool:
        if not settings.is_smtp_configured:
            return False

        try:
            logger.info(f"Dispatching report notification for {report.incident_id} to {settings.NOTIFICATION_EMAIL}...")
            
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[OpsGenie-Lite] Triage Report: {report.incident_id} ({report.risk_assessment.category} Risk)"
            msg["From"] = settings.SMTP_FROM
            msg["To"] = settings.NOTIFICATION_EMAIL

            body = (
                f"OpsGenie-Lite Incident Triage Report\n"
                f"====================================\n"
                f"Incident: {report.incident_id}\n"
                f"Risk Score: {report.risk_assessment.score}/100 ({report.risk_assessment.category})\n"
                f"Summary: {report.executive_summary}\n\n"
                f"Hypotheses Count: {len(report.hypotheses)}\n"
                f"Recommendations Count: {len(report.recommendations)}\n"
                f"Completed At: {report.completed_at}\n"
            )
            msg.attach(MIMEText(body, "plain"))

            # Send via SMTP server (with safe timeout)
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=5) as server:
                server.starttls()
                if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM, [settings.NOTIFICATION_EMAIL], msg.as_string())

            logger.info("Notification email dispatched successfully.")
            return True
        except Exception as e:
            # Safe warning logging without revealing credentials
            logger.warning(f"Optional SMTP notification failed ({type(e).__name__}): {str(e)}. Persisted report is unaffected.")
            return False
