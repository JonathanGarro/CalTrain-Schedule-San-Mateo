import subprocess
import os
import time


def first_boot_setup():
    """handle first boot wifi setup"""

    # check if we have wifi configured
    if not os.path.exists('/etc/wpa_supplicant/wpa_supplicant.conf'):
        # no wifi configured, start hotspot mode
        create_hotspot()
        show_setup_message()
        wait_for_wifi_config()

    # wifi configured, start display
    start_display()


def create_hotspot():
    """create wifi hotspot for initial setup"""
    # use RaspAP or create_ap package
    subprocess.run(['sudo', 'systemctl', 'start', 'hostapd'])
    subprocess.run(['sudo', 'systemctl', 'start', 'dnsmasq'])


def show_setup_message():
    """show setup instructions on display"""
    display.clear()
    display.draw_text(2, 10, "Setup Mode", (255, 255, 0))
    display.draw_text(2, 20, "Connect to WiFi:")
    display.draw_text(2, 30, "CaltrainBox-A3F2")
    display.show()