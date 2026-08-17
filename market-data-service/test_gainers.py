from nsepython import nse_get_top_gainers
import json

def test_gainers():
    print("Testing top gainers...")
    try:
        data = nse_get_top_gainers()
        if data and 'data' in data:
            print(f"Success! Found {len(data['data'])} gainers.")
            print(f"Top: {data['data'][0]['symbol']} - {data['data'][0]['lastPrice']}")
        else:
            print("Failed.")
            print(data)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_gainers()
