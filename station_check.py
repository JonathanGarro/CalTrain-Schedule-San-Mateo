# check_stop_ids.py
# find the correct stop ids for san mateo station

import os
import requests
from dotenv import load_dotenv
import zipfile
import io
import csv

load_dotenv()
API_TOKEN = os.getenv('API_TOKEN_511')


def check_san_mateo_stops():
    """download gtfs and find all san mateo stop ids"""
    url = "http://api.511.org/transit/datafeeds"
    params = {
        "api_key": API_TOKEN,
        "operator_id": "CT"
    }

    response = requests.get(url, params=params)
    response.raise_for_status()

    z = zipfile.ZipFile(io.BytesIO(response.content))

    # look at stops.txt to find san mateo
    print("searching for san mateo stops:")
    print("=" * 60)

    with z.open('stops.txt') as f:
        reader = csv.DictReader(io.TextIOWrapper(f, 'utf-8'))
        for row in reader:
            if 'san mateo' in row['stop_name'].lower():
                print(f"stop_id: {row['stop_id']}")
                print(f"stop_name: {row['stop_name']}")
                print(f"stop_desc: {row.get('stop_desc', 'N/A')}")
                print()


if __name__ == "__main__":
    check_san_mateo_stops()