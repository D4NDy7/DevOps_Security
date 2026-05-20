import os
from flask import Flask, jsonify

app = Flask(__name__)

DB_HOST = os.environ.get('DB_HOST', 'db')

@app.route('/')
def index():
    return jsonify({"status": "running"})

@app.route('/health')
def health():
    return jsonify({"healthy": True})

# /debug endpoint removed — it leaked all environment variables

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
