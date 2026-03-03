import logging

# ──────────────────────────────────────────────────────────────
#  EMAIL NOTIFICATION SIMULATION
#  In production, you'd use a service like SendGrid, AWS SES,
#  or Mailgun to send real emails. For this demo, we log a
#  formatted "email" to the terminal so you can see what the
#  notification would look like.
#
#  Why not just call an email API directly?
#  - You need an account + API key for real email services
#  - Emails sent from localhost often get flagged as spam
#  - For learning, the terminal output is instant and free
# ──────────────────────────────────────────────────────────────

logger = logging.getLogger("equihealth.notifications")


def simulate_email_alert(
    equipment_name: str,
    status: str,
    confidence: float,
    reasoning: str,
    recommended_action: str,
    temperature: float,
    vibration: float,
    pressure: float,
) -> dict:
    """
    Simulates sending an email alert by printing a formatted
    email to the terminal. Returns the notification data so
    it can be included in the WebSocket broadcast.
    """
    logger.info("")
    logger.info("=" * 60)
    logger.info("\033[1;31m📧 SIMULATED EMAIL ALERT\033[0m")
    logger.info("=" * 60)
    logger.info(f"  To:      maintenance-team@equihealth.example.com")
    logger.info(f"  From:    alerts@equihealth.example.com")
    logger.info(f"  Subject: ⚠️ CRITICAL ALERT — {equipment_name}")
    logger.info(f"  ─────────────────────────────────────────")
    logger.info(f"  Equipment '{equipment_name}' has been flagged as CRITICAL.")
    logger.info(f"")
    logger.info(f"  Status:      {status.upper()}")
    logger.info(f"  Confidence:  {confidence:.0%}")
    logger.info(f"  Reasoning:   {reasoning}")
    logger.info(f"  Action:      {recommended_action}")
    logger.info(f"")
    logger.info(f"  Sensor Values:")
    logger.info(f"    Temperature: {temperature}°C")
    logger.info(f"    Vibration:   {vibration} mm/s")
    logger.info(f"    Pressure:    {pressure} PSI")
    logger.info(f"  ─────────────────────────────────────────")
    logger.info(f"  (In production, this would use SendGrid/AWS SES)")
    logger.info("=" * 60)
    logger.info("")

    return {
        "sent": True,
        "message": f"CRITICAL: {equipment_name} needs immediate attention — {reasoning}",
    }
