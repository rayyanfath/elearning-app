from serverless_wsgi import handle_request
import sys
import os

# Arahkan ke folder app.py utama
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app

def handler(event, context):
    return handle_request(app, event, context)
