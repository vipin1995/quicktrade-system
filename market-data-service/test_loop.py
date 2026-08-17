from nsepython import nse_quote
import time

def test_loop():
    stocks = ["RELIANCE", "TCS", "HDFCBANK", "SBIN", "ICICIBANK"]
    for s in stocks:
        print(f"Fetching {s}...")
        try:
            q = nse_quote(s)
            if q and 'priceInfo' in q:
                print(f"  {s}: {q['priceInfo']['lastPrice']}")
            else:
                print(f"  {s}: Failed structure")
        except Exception as e:
            print(f"  {s}: Error {e}")
        time.sleep(2)

if __name__ == "__main__":
    test_loop()
