# wifi_setup.py
from flask import Flask, render_template, request, redirect
import subprocess

app = Flask(__name__)


@app.route('/')
def setup_page():
    """show wifi setup page - works as captive portal"""
    # scan for available networks
    networks = scan_wifi_networks()
    return render_template('wifi_setup.html', networks=networks)


@app.route('/connect', methods=['POST'])
def connect_wifi():
    """connect to selected wifi network"""
    ssid = request.form['ssid']
    password = request.form['password']

    # write to wpa_supplicant
    configure_wifi(ssid, password)

    # test connection
    if test_connection():
        # success! show next step
        return render_template('setup_success.html',
                               device_ip=get_device_ip(),
                               qr_code=generate_qr_code())
    else:
        return render_template('wifi_setup.html',
                               error="Could not connect. Check password?")


def scan_wifi_networks():
    """scan for available wifi networks"""
    result = subprocess.run(['sudo', 'iwlist', 'wlan0', 'scan'],
                            capture_output=True, text=True)
    # parse output to get network names
    networks = parse_scan_results(result.stdout)
    return networks