"""Start with: python -m flask --app app run --host 127.0.0.1 --port 5000."""
import logging

from secure_notes.web import create_app

# The development access log otherwise prints the OAuth callback query string.
logging.getLogger("werkzeug").setLevel(logging.WARNING)
app = create_app()
