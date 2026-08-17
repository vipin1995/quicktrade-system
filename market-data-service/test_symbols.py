from nsepython import nse_eq_symbols
import json

def test_symbols():
    print("Testing symbols fetch...")
    try:
        symbols = nse_eq_symbols()
        if symbols:
            print(f"Success! Found {len(symbols)} symbols.")
            print(f"Example: {symbols[:5]}")
        else:
            print("Failed.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_symbols()
