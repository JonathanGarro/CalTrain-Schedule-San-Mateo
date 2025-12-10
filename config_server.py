# config_server.py (enhanced version)
from flask import Flask, render_template, request, jsonify
import json
import qrcode
import io
import base64

app = Flask(__name__)


@app.route('/')
def index():
    """main config page - mobile friendly"""
    config = load_config()

    # check if this is first-time setup
    if not config.get('configured'):
        return render_template('first_time_setup.html',
                               stations=get_stations())
    else:
        return render_template('config.html',
                               config=config,
                               stations=get_stations())


@app.route('/setup/complete', methods=['POST'])
def complete_setup():
    """save first-time setup and start display"""
    config = request.json
    config['configured'] = True
    save_config(config)

    # restart display with new config
    restart_display_service()

    return jsonify({'status': 'success',
                    'message': 'Display starting!'})