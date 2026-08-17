from nsepython import nsefetch
import json

def test_nse_proper():
    print("Testing NSE with home page hit first...")
    try:
        # Step 1: Hit home page to get cookies
        home_url = "https://www.nseindia.com/"
        # nsefetch usually handles this, but let's try a direct sequence
        print("Hiting home page...")
        nsefetch(home_url) 
        
        # Step 2: Hit the API
        print("Hiting NIFTY 50 stocks API...")
        api_url = "https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%2050"
        payload = nsefetch(api_url)
        
        if payload and 'data' in payload:
            print(f"Success! {len(payload['data'])} stocks found.")
            print(f"First: {payload['data'][0]['symbol']}")
        else:
            print("Failed.")
            print(payload)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_nse_proper()
