"""
Portfolio Contact Form — FastAPI Backend
------------------------------------------
Receives submissions from the "Send a Message" form on the portfolio site,
validates them, and emails them to you via Resend's API.

Run locally:
    pip install -r requirements.txt
    uvicorn main:app --reload

The server will start at: http://127.0.0.1:8000
"""

import os
import requests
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
RESEND_API_KEY = os.getenv("re_S1kJZPQ8_8vDJtRd7W68cH8vFZJJxhN5x")
RECEIVER_EMAIL = os.getenv("hurriaibrar96@gmail.com")
FROM_EMAIL = "onboarding@resend.dev"  # Resend's default sender until you verify your own domain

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
    if not RESEND_API_KEY or not RECEIVER_EMAIL:
        # Email isn't configured yet — silently skip sending.
        # The message is still safely stored in messages_log.txt.
        return

    response = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {RESEND_API_KEY}"},
        json={
            "from": FROM_EMAIL,
            "to": [RECEIVER_EMAIL],
            "subject": f"Portfolio Contact: {data.subject}",
            "text": (
                f"You received a new message from your portfolio contact form.\n\n"
                f"Name: {data.name}\n"
                f"Email: {data.email}\n"
                f"Subject: {data.subject}\n\n"
                f"Message:\n{data.message}\n"
            ),
        },
    )

    if response.status_code >= 400:
        raise Exception(f"Resend API error: {response.status_code} - {response.text}")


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