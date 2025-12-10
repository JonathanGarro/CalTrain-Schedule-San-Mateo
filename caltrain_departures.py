# caltrain_display.py
# display next departing trains - works on both mac (simulation) and raspberry pi (led matrix)

import os
import sys
import requests
from datetime import datetime
from dotenv import load_dotenv
from google.transit import gtfs_realtime_pb2
import zipfile
import io
import csv
import time

# load environment variables
load_dotenv()
API_TOKEN = os.getenv('API_TOKEN_511')

# san mateo station ids (both directions) - CORRECTED
STATION_IDS = ["70091", "70092"]

# cache for trip route data
TRIP_ROUTES = {}
ROUTE_NAMES = {}

# try to import rgb matrix library (only available on raspberry pi)
try:
    from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics
    HAS_MATRIX = True
except ImportError:
    HAS_MATRIX = False
    print("running in simulation mode (no led matrix detected)")
    print()


class TrainDisplay:
    def __init__(self, simulate=False):
        self.simulate = simulate or not HAS_MATRIX

        if not self.simulate:
            # configure the matrix
            options = RGBMatrixOptions()
            options.rows = 32
            options.cols = 64
            options.chain_length = 1
            options.parallel = 1
            options.hardware_mapping = 'adafruit-hat'

            self.matrix = RGBMatrix(options=options)
            self.canvas = self.matrix.CreateFrameCanvas()
            self.font = graphics.Font()
            self.font.LoadFont("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")

    def clear(self):
        """clear the display"""
        if self.simulate:
            print("\n" + "=" * 60)
            print("CALTRAIN DEPARTURES - SAN MATEO")
            print("=" * 60)
        else:
            self.canvas.Clear()

    def draw_text(self, x, y, text, color=(255, 255, 255)):
        """draw text at position with color"""
        if self.simulate:
            print(f"  {text}")
        else:
            r, g, b = color
            text_color = graphics.Color(r, g, b)
            graphics.DrawText(self.canvas, self.font, x, y, text_color, text)

    def show(self):
        """update the display"""
        if self.simulate:
            print("=" * 60)
        else:
            self.canvas = self.matrix.SwapOnVSync(self.canvas)


def download_gtfs_schedule():
    """download and parse static gtfs schedule data"""
    url = "http://api.511.org/transit/datafeeds"
    params = {
        "api_key": API_TOKEN,
        "operator_id": "CT"
    }

    response = requests.get(url, params=params)
    response.raise_for_status()

    z = zipfile.ZipFile(io.BytesIO(response.content))

    with z.open('trips.txt') as f:
        reader = csv.DictReader(io.TextIOWrapper(f, 'utf-8'))
        for row in reader:
            TRIP_ROUTES[row['trip_id']] = row['route_id']

    with z.open('routes.txt') as f:
        reader = csv.DictReader(io.TextIOWrapper(f, 'utf-8'))
        for row in reader:
            ROUTE_NAMES[row['route_id']] = {
                'short_name': row['route_short_name'],
                'long_name': row['route_long_name']
            }


def get_train_type_short(trip_id):
    """get abbreviated train type for display"""
    if trip_id not in TRIP_ROUTES:
        return "?"

    route_id = TRIP_ROUTES[trip_id]
    if route_id not in ROUTE_NAMES:
        return "?"

    route_info = ROUTE_NAMES[route_id]
    short_name = route_info['short_name'].lower()

    # determine type based on route short name
    if 'local' in short_name:
        return "Local"
    elif 'limited' in short_name:
        return "Ltd"
    elif 'express' in short_name:
        return "Express"
    elif 'south county' in short_name:
        return "SoCo"
    else:
        return route_info['short_name']


def get_trip_updates():
    """fetch trip updates from 511 api"""
    url = "http://api.511.org/transit/TripUpdates"
    params = {
        "api_key": API_TOKEN,
        "agency": "CT"
    }

    response = requests.get(url, params=params)
    response.raise_for_status()

    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)

    return feed


def get_next_departures(max_trains=3):
    """get next departing trains from san mateo"""
    feed = get_trip_updates()
    current_time = datetime.now().timestamp()

    departures = []

    for entity in feed.entity:
        if entity.HasField('trip_update'):
            trip = entity.trip_update

            for stop_time_update in trip.stop_time_update:
                if stop_time_update.stop_id in STATION_IDS:
                    if stop_time_update.HasField('departure'):
                        departure_time = stop_time_update.departure.time

                        if departure_time > current_time:
                            direction = "NB" if stop_time_update.stop_id == "70091" else "SB"
                            trip_id = trip.trip.trip_id

                            departures.append({
                                'trip_id': trip_id,
                                'train_type': get_train_type_short(trip_id),
                                'direction': direction,
                                'departure_time': departure_time,
                                'minutes_until': int((departure_time - current_time) / 60)
                            })

    departures.sort(key=lambda x: x['departure_time'])
    return departures[:max_trains]


def display_trains(display, trains):
    """display trains on the matrix"""
    display.clear()

    if not trains:
        display.draw_text(2, 10, "No trains")
        display.draw_text(2, 20, "scheduled")
        display.show()
        return

    # for 64x32 matrix, show 3 trains with compact layout
    y_positions = [8, 18, 28]

    for i, train in enumerate(trains[:3]):
        if i >= len(y_positions):
            break

        y = y_positions[i]
        dt = datetime.fromtimestamp(train['departure_time'])

        # format: "NB Local 2:53p 20m"
        time_str = dt.strftime('%I:%M').lstrip('0')
        line = f"{train['direction']} {train['train_type']} {time_str} {train['minutes_until']}m"

        # color coding based on time
        if train['minutes_until'] < 10:
            color = (255, 0, 0)  # red - leave now
        elif train['minutes_until'] < 20:
            color = (255, 255, 0)  # yellow - start wrapping up
        else:
            color = (0, 255, 0)  # green - plenty of time

        display.draw_text(2, y, line, color)

    display.show()


def main():
    """main loop"""
    print("loading gtfs schedule data...")
    download_gtfs_schedule()
    print(f"loaded {len(TRIP_ROUTES)} trips")
    print()

    # create display (will auto-detect if on raspberry pi)
    display = TrainDisplay()

    try:
        while True:
            trains = get_next_departures(max_trains=3)
            display_trains(display, trains)

            # refresh every 2 minutes
            time.sleep(120)

    except KeyboardInterrupt:
        print("\nstopping display")
        if not display.simulate:
            display.matrix.Clear()


if __name__ == "__main__":
    main()