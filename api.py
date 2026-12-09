"""Start the web API (ManyChat webhook + REST):  python api.py

For production use a WSGI server, for example:
    gunicorn -w 2 -b 0.0.0.0:8000 "api:app"
"""
import os

from channels.web import create_app
from config import get_settings

app = create_app(get_settings())

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
