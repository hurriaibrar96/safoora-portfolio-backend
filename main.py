"""
Portfolio Contact Form — FastAPI Backend
------------------------------------------
Receives submissions from the "Send a Message" form on the portfolio site,
validates them, and emails them to you via SMTP (Gmail by default).

Run locally:
    pip install -r requirements.txt
    uvicorn main:app --reload

The server will start at: http://127.0.0.1:8000
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from dotenv import load_dotenv

load_dotenv()  # reads variables from a local .env file

app = FastAPI(title="Portfolio Contact API")

# ------------------------------------------------------------------
# CORS — allows your portfolio page (served from anywhere, including
# a plain "Live Server" / file:// context) to call this API.
# For production, replace "*" with your actual site URL.
# ------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------------------------------
# Email configuration — set these in a .env file (see .env.example)
# ------------------------------------------------------------------
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")        # the account that SENDS the email
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")      # Gmail App Password (not your normal password)
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL", EMAIL_ADDRESS)  # where messages land (defaults to same inbox)
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

# Fallback log file — every submission is also appended here,
# so nothing is lost even if email sending fails or isn't configured yet.
LOG_FILE = os.path.join(os.path.dirname(__file__), "messages_log.txt")


class ContactForm(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    subject: str = Field(..., min_length=1, max_length=150)
    message: str = Field(..., min_length=1, max_length=3000)


def save_to_log(data: ContactForm) -> None:
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(
            f"[{datetime.now().isoformat(timespec='seconds')}] "
            f"{data.name} <{data.email}> — {data.subject}\n"
            f"{data.message}\n"
            f"{'-'*60}\n"
        )


def send_email(data: ContactForm) -> None:
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        # Email isn't configured yet — silently skip sending.
        # The message is still safely stored in messages_log.txt.
        return

    msg = MIMEMultipart()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = RECEIVER_EMAIL
    msg["Subject"] = f"Portfolio Contact: {data.subject}"

    body = (
        f"You received a new message from your portfolio contact form.\n\n"
        f"Name: {data.name}\n"
        f"Email: {data.email}\n"
        f"Subject: {data.subject}\n\n"
        f"Message:\n{data.message}\n"
    )
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)


@app.get("/")
def health_check():
    return {"status": "ok", "message": "Portfolio contact API is running."}


@app.post("/contact")
def contact(data: ContactForm):
    try:
        save_to_log(data)
    except Exception:
        # Logging failure shouldn't block the response — email is the primary path.
        pass

    try:
        send_email(data)
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Message was saved but the email could not be sent: {e}",
        )

    return {"status": "success", "message": "Your message has been sent successfully."}