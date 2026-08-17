import requests
import time

BASE_URL = "http://localhost:8002"

def test_health():
    print("\n--- Testing Health Endpoint ---")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Payload: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")

def test_price_fetch():
    print("\n--- Testing Price Fetch ---")
    symbols = ["NIFTY_50", "NIFTY_BANK"]
    for sym in symbols:
        try:
            response = requests.get(f"{BASE_URL}/market/price/{sym}")
            print(f"Symbol: {sym}")
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"  Price: {data['price']}")
                print(f"  Source: {data['source']}")
                print(f"  Stale: {data['stale']}")
                print(f"  Age: {data['age_seconds']}s")
            else:
                print(f"  Error: {response.text}")
        except Exception as e:
            print(f"  Request Failed: {e}")

if __name__ == "__main__":
    print("Ensure the Market Data Service is running (uvicorn main:app --port 8002)")
    test_health()
    test_price_fetch()
