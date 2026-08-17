import requests
import json

def test_direct_requests():
    print("Testing direct requests with modern headers...")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://www.nseindia.com/",
    }
    
    session = requests.Session()
    session.headers.update(headers)
    
    try:
        # Step 1: Hit Home Page
        print("Hiting home page...")
        session.get("https://www.nseindia.com/", timeout=10)
        
        # Step 2: Hit API
        print("Hiting NIFTY 50 API...")
        # api_url = "https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%2050"
        api_url = "https://www.nseindia.com/api/allIndices"
        response = session.get(api_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"Success! Found data.")
            # print(json.dumps(data, indent=2)[:500])
        else:
            print(f"Failed with status {response.status_code}")
            
        # Step 3: Try Equity Quote
        print("Hiting RELIANCE quote API...")
        api_url = "https://www.nseindia.com/api/quote-equity?symbol=RELIANCE"
        response = session.get(api_url, timeout=10)
        if response.status_code == 200:
            print("RELIANCE Success!")
            data = response.json()
            print(f"Price: {data['priceInfo']['lastPrice']}")
        else:
            print(f"RELIANCE Failed with status {response.status_code}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_direct_requests()
