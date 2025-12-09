import os
import requests
from datetime import datetime
from dotenv import load_dotenv
from google.transit import gtfs_realtime_pb2
import zipfile
import io
import csv

load_dotenv()
API_TOKEN = os.getenv('API_TOKEN_511')

# san mateo station ids (both directions)
STATION_IDS = ["70261", "70262"]

# cache for trip route data
TRIP_ROUTES = {}
ROUTE_NAMES = {}


def download_gtfs_schedule():
    """download and parse static gtfs schedule data"""
    url = "http://api.511.org/transit/datafeeds"
    params = {
        "api_key": API_TOKEN,
        "operator_id": "CT"
    }

    response = requests.get(url, params=params)
    response.raise_for_status()

    # the response is a zip file
    z = zipfile.ZipFile(io.BytesIO(response.content))

    # parse trips.txt to map trip_id to route_id
    with z.open('trips.txt') as f:
        reader = csv.DictReader(io.TextIOWrapper(f, 'utf-8'))
        for row in reader:
            TRIP_ROUTES[row['trip_id']] = row['route_id']

    # parse routes.txt to map route_id to route name/type
    with z.open('routes.txt') as f:
        reader = csv.DictReader(io.TextIOWrapper(f, 'utf-8'))
        for row in reader:
            ROUTE_NAMES[row['route_id']] = {
                'short_name': row['route_short_name'],
                'long_name': row['route_long_name']
            }


def get_train_type(trip_id):
    """determine train type from trip and route data"""
    if trip_id not in TRIP_ROUTES:
        return "unknown"

    route_id = TRIP_ROUTES[trip_id]
    if route_id not in ROUTE_NAMES:
        return "unknown"

    route_info = ROUTE_NAMES[route_id]
    long_name = route_info['long_name'].lower()

    # determine type based on route long name
    if 'local' in long_name:
        return "local"
    elif 'limited' in long_name:
        return "limited"
    elif 'baby bullet' in long_name or 'bullet' in long_name:
        return "baby bullet"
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

    # parse protobuf format
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)

    return feed


def debug_all_san_mateo_stops():
    """show all san mateo stops in the feed regardless of time"""
    feed = get_trip_updates()
    current_time = datetime.now().timestamp()

    print("all san mateo stops in feed:")
    print("=" * 60)

    for entity in feed.entity:
        if entity.HasField('trip_update'):
            trip = entity.trip_update

            for stop_time_update in trip.stop_time_update:
                if stop_time_update.stop_id in STATION_IDS:
                    trip_id = trip.trip.trip_id
                    direction = "northbound" if stop_time_update.stop_id == "70261" else "southbound"

                    if stop_time_update.HasField('departure'):
                        departure_time = stop_time_update.departure.time
                        dt = datetime.fromtimestamp(departure_time)
                        minutes_until = int((departure_time - current_time) / 60)
                        is_future = "FUTURE" if departure_time > current_time else "PAST"

                        print(
                            f"{direction} - trip {trip_id} - {dt.strftime('%I:%M %p')} ({minutes_until} min) [{is_future}]")


def get_next_departure():
    """get next departing train from san mateo"""
    feed = get_trip_updates()
    current_time = datetime.now().timestamp()

    departures = []

    for entity in feed.entity:
        if entity.HasField('trip_update'):
            trip = entity.trip_update

            for stop_time_update in trip.stop_time_update:
                # check if this stop is san mateo (either direction)
                if stop_time_update.stop_id in STATION_IDS:
                    if stop_time_update.HasField('departure'):
                        departure_time = stop_time_update.departure.time

                        # only include future departures
                        if departure_time > current_time:
                            # determine direction based on stop id
                            direction = "northbound" if stop_time_update.stop_id == "70261" else "southbound"
                            trip_id = trip.trip.trip_id

                            departures.append({
                                'trip_id': trip_id,
                                'train_type': get_train_type(trip_id),
                                'direction': direction,
                                'departure_time': departure_time,
                                'minutes_until': int((departure_time - current_time) / 60)
                            })

    # sort by departure time
    departures.sort(key=lambda x: x['departure_time'])

    return departures[:5] if departures else []


def main():
    try:
        print("downloading gtfs schedule data...")
        download_gtfs_schedule()
        print(f"loaded {len(TRIP_ROUTES)} trips and {len(ROUTE_NAMES)} routes")
        print()

        print(f"current time: {datetime.now().strftime('%I:%M %p')}")
        print()

        debug_all_san_mateo_stops()
        print()

        next_trains = get_next_departure()

        if next_trains:
            print("next trains departing from san mateo:")
            print("-" * 50)
            for train in next_trains:
                dt = datetime.fromtimestamp(train['departure_time'])
                print(f"{train['direction']} - {train['train_type']}")
                print(f"trip: {train['trip_id']}")
                print(f"departs: {dt.strftime('%I:%M %p')} (in {train['minutes_until']} min)")
                print()
        else:
            print("no upcoming departures found")

    except Exception as e:
        print(f"error fetching data: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()