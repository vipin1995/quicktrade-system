from nsepython import nsefetch
import json

def test_raw_equity():
    print("Testing raw equity quote...")
    # This is the actual API URL NSE uses for equity quotes
    url = "https://www.nseindia.com/api/quote-equity?symbol=RELIANCE"
    try:
        payload = nsefetch(url)
        if payload and 'priceInfo' in payload:
            print(f"Success! Price: {payload['priceInfo']['lastPrice']}")
        else:
            print("Failed. Payload structure:")
            print(json.dumps(payload, indent=2)[:500])
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_raw_equity()
