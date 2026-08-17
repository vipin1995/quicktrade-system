import requests
import time
import sys

BASE_URL = "http://localhost:8002"

def print_header(msg):
    print(f"\n{'='*50}\n{msg}\n{'='*50}")

def test_health():
    print_header("TEST 1: Health Check & Connectivity")
    try:
        response = requests.get(f"{BASE_URL}/health")
        data = response.json()
        print(f"Status Code: {response.status_code}")
        print(f"Overall Status: {data.get('status')}")
        print(f"Redis Connected: {data.get('redis_connected')}")
        print(f"L1 Cache Size: {data.get('l1_cache_size')}")
        return True
    except Exception as e:
        print(f"FAILED: Service might not be running at {BASE_URL}. Error: {e}")
        return False

def test_price_endpoints():
    print_header("TEST 2: Price Fetching & Fault Tolerance")
    symbols = ["NIFTY_50", "NIFTY_BANK", "INVALID_SYM"]
    
    for sym in symbols:
        print(f"\nFetching: {sym}")
        try:
            response = requests.get(f"{BASE_URL}/market/price/{sym}")
            print(f"  HTTP Status: {response.status_code}")
            
            if response.status_code == 200:
                d = response.json()
                print(f"  Price: {d['price']}")
                print(f"  Source: {d['source']} (L1=In-Memory, Redis=L2)")
                print(f"  Age: {d['age_seconds']}s (Stale={d['stale']})")
            elif response.status_code == 404:
                print(f"  Expected Result: Symbol not found in watchlist.")
            elif response.status_code == 503:
                print(f"  Expected Result: Data too stale (Circuit Breaker tripped).")
            else:
                print(f"  Unexpected Error: {response.text}")
        except Exception as e:
            print(f"  Request Failed: {e}")

def test_data_consistency():
    print_header("TEST 3: Live Update Monitoring (30 seconds)")
    print("Monitoring NIFTY_50 for updates...")
    last_price = None
    
    for i in range(3):
        try:
            response = requests.get(f"{BASE_URL}/market/price/NIFTY_50")
            if response.status_code == 200:
                price = response.json()['price']
                status = "CHANGED" if last_price and price != last_price else "FETCHED"
                print(f"  [{i+1}] Price: {price} ({status})")
                last_price = price
            else:
                print(f"  [{i+1}] Error: {response.status_code}")
        except Exception as e:
            print(f"  Error: {e}")
        time.sleep(10)

if __name__ == "__main__":
    if not test_health():
        sys.exit(1)
    test_price_endpoints()
    test_data_consistency()
    print_header("TEST SUITE COMPLETE")
