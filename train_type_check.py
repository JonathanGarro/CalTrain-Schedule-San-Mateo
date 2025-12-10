# check_routes.py
# see what route names actually look like in the gtfs data

import os
import requests
from dotenv import load_dotenv
import zipfile
import io
import csv

load_dotenv()
API_TOKEN = os.getenv('API_TOKEN_511')


def check_route_names():
    """download gtfs and show all route names"""
    url = "http://api.511.org/transit/datafeeds"
    params = {
        "api_key": API_TOKEN,
        "operator_id": "CT"
    }

    response = requests.get(url, params=params)
    response.raise_for_status()

    z = zipfile.ZipFile(io.BytesIO(response.content))

    print("caltrain routes:")
    print("=" * 60)

    with z.open('routes.txt') as f:
        reader = csv.DictReader(io.TextIOWrapper(f, 'utf-8'))
        for row in reader:
            print(f"route_id: {row['route_id']}")
            print(f"short_name: {row['route_short_name']}")
            print(f"long_name: {row['route_long_name']}")
            print()


if __name__ == "__main__":
    check_route_names()