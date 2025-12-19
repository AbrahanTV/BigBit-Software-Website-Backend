from __future__ import annotations
import os
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email
from flask import Flask, request, jsonify
from flask_cors import CORS
from pydantic import BaseModel, EmailStr, Field, ValidationError
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
origins_env = os.getenv("CORS_ORIGINS")
if origins_env:
    allowed_origins = [o.strip() for o in origins_env.split(",") if o.strip()]
else:
    allowed_origins = ["http://localhost:5173", "http://127.0.0.1:5173", ]

CORS(
    app,
    resources={r"/api/*": {"origins": allowed_origins}},
    supports_credentials=True,
    methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"]
)

# ---------------- Pydantic model (v2 style) ----------------
class ContactPayload(BaseModel):
    name: str = Field(
        strip_whitespace=True,
        min_length=1,
        max_length=100
    )
    
    lastName: str = Field(
        strip_whitespace=True,
        min_length=1,
        max_length=100
    )

    email: EmailStr

    companyName: str | None = Field(
        strip_whitespace=True,
        max_length=150
    )

    message: str = Field(
        strip_whitespace=True,
        min_length=1,
        max_length=5000
    )

    emailHtml: str | None = Field(
        default=None,
        description="Optional rendered HTML for the confirmation email body"
    )

# ---------------- Email sending ----------------

SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY")
MAIL_TO = os.getenv("MAIL_TO")
MAIL_FROM = os.getenv("MAIL_FROM")

def send_email(payload: ContactPayload) -> None:


#EMAIL TO USER
    user_subject = "Thank you for reaching out!"
    user_text = "Our team is checking out your info and we'll get back to you soon."

    if getattr(payload, 'emailHtml', None):
        message_user = Mail(
            from_email=Email(MAIL_FROM, "BigBit Software"),
            to_emails=payload.email,
            subject=user_subject,
            html_content=payload.emailHtml,
            plain_text_content=user_text,
        )
    else:
        message_user = Mail(
            from_email=Email(MAIL_FROM, "BigBit Software"),
            to_emails=payload.email,
            subject=user_subject,
            plain_text_content=user_text,
        )
        

#EMAIL TO US
    internal_subject = f"New Query from {payload.name} {payload.lastName}"
    
    internal_text = (
        f"Name: {payload.name} \n"
        f"Company: {payload.companyName} \n"
        f"Email: {payload.email} \n"
        f"Message: {payload.message} \n"
    )

    message_internal = Mail(
        from_email = Email(MAIL_FROM, "BigBit Software"),
        to_emails = MAIL_TO,
        subject =  internal_subject,
        plain_text_content = internal_text
    )

    sg = SendGridAPIClient(SENDGRID_API_KEY)
    sg.send(message_user)
    sg.send(message_internal)


@app.route("/api/contact", methods=['POST'])
def contact():
    # Accept JSON payload or fallback to form-encoded
    payload_json = request.get_json(silent=True)


    if not isinstance(payload_json, dict):
        return jsonify({'ok': False, 'error': 'Invalid JSON body'}), 400

    try:
        data = ContactPayload(**payload_json)

    except ValidationError as e:
        return jsonify({"ok": False, "error": "Validation failed", "details": e.errors()}), 422
    
    try:
        send_email(data)
    except Exception as e:
        return jsonify({"ok": False, "error": "Email sent failed"}), 500

    return jsonify({"ok": True}), 200

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5050)
    
""" if __name__ == "__main__":
    app.run(debug=True, port=5050) """
