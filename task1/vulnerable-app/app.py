import os
from flask import Flask, jsonify

app = Flask(__name__)

DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_USER = os.environ.get('DB_USER', 'admin')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'changeme')
API_KEY = os.environ.get('API_KEY', 'no-key')

@app.route('/')
def index():
    return jsonify({"status": "running", "db_host": DB_HOST})

@app.route('/health')
def health():
    return jsonify({"healthy": True, "db_user": DB_USER})

@app.route('/debug')
def debug():
    # Dangerous endpoint — exposes all env vars
    return jsonify(dict(os.environ))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
