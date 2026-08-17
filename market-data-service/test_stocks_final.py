from nsepython import nse_quote_ltp
import time

def test_stocks():
    watchlist = ["RELIANCE", "TCS", "HDFCBANK", "INFY"]
    for symbol in watchlist:
        print(f"Fetching {symbol}...")
        try:
            # nsepython uses its own session management
            price = nse_quote_ltp(symbol)
            print(f"  {symbol}: {price}")
        except Exception as e:
            print(f"  {symbol}: Error -> {e}")
        time.sleep(1)

if __name__ == "__main__":
    test_stocks()
