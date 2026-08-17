import time
import random
import math
from typing import List, Dict, Any

# Map timeframe string to seconds
TIMEFRAME_SECONDS = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "1h": 3600,
    "1d": 86400
}

# Default base prices per stock symbol for seed generation
STOCK_BASE_PRICES = {
    "RELIANCE": 2950.0,
    "TCS": 4120.0,
    "INFY": 1820.0,
    "HDFCBANK": 1640.0,
    "ICICIBANK": 1210.0,
    "BHARTIARTL": 1450.0,
    "SBIN": 840.0,
    "ITC": 490.0,
    "TATAMOTORS": 1020.0,
    "SUNPHARMA": 1710.0,
    "NTPC": 410.0,
    "MARUTI": 12400.0,
    "TITAN": 3450.0,
    "BAJFINANCE": 6890.0,
    "ZOMATO": 260.0,
    "PAYTM": 720.0,
    "JIOFIN": 340.0,
    "SUZLON": 65.0,
    "NIFTY_50": 24500.0,
    "NIFTY_BANK": 51200.0,
    "BSE_SENSEX": 80400.0
}


def get_base_price(symbol: str) -> float:
    symbol = symbol.upper()
    if symbol in STOCK_BASE_PRICES:
        return STOCK_BASE_PRICES[symbol]
    
    # Generate deterministic base price from symbol string hash
    hash_val = sum(ord(c) for c in symbol)
    base = 100.0 + (hash_val % 3500)
    return float(round(base, 2))


def generate_historical_candles(
    symbol: str, 
    timeframe: str = "1m", 
    limit: int = 150
) -> List[Dict[str, Any]]:
    """
    Generates realistic historical OHLCV candlestick data for TradingView lightweight-charts.
    """
    symbol = symbol.upper()
    step_seconds = TIMEFRAME_SECONDS.get(timeframe, 60)
    base_price = get_base_price(symbol)
    
    now = int(time.time())
    # Align current time to timeframe boundary
    current_bucket = (now // step_seconds) * step_seconds
    start_time = current_bucket - (limit * step_seconds)
    
    candles = []
    curr_price = base_price
    
    # Random seed based on symbol + timeframe for consistent baseline trend
    rng = random.Random(f"{symbol}_{timeframe}")
    
    for i in range(limit):
        candle_time = start_time + (i * step_seconds)
        
        # Volatility percentage per candle (0.1% to 0.4%)
        volatility = 0.0015 if timeframe in ["1m", "5m"] else 0.004
        
        # Micro drift
        change = rng.uniform(-volatility, volatility)
        open_p = curr_price
        close_p = round(open_p * (1.0 + change), 2)
        
        # High and Low wicks
        wick1 = round(rng.uniform(0.0001, volatility * 1.2) * open_p, 2)
        wick2 = round(rng.uniform(0.0001, volatility * 1.2) * open_p, 2)
        
        high_p = max(open_p, close_p) + wick1
        low_p = max(0.5, min(open_p, close_p) - wick2)
        
        high_p = round(high_p, 2)
        low_p = round(low_p, 2)
        
        # Volume
        volume = rng.randint(500, 45000)
        
        candles.append({
            "time": candle_time,
            "open": open_p,
            "high": high_p,
            "low": low_p,
            "close": close_p,
            "volume": volume
        })
        
        curr_price = close_p
        
    return candles


class LiveCandleAggregator:
    """
    Aggregates incoming price ticks into live OHLC candle bars.
    """
    def __init__(self):
        self._current_candles: Dict[str, Dict[str, Any]] = {}

    def process_tick(self, symbol: str, price: float, timeframe: str = "1m") -> Dict[str, Any]:
        symbol = symbol.upper()
        step_seconds = TIMEFRAME_SECONDS.get(timeframe, 60)
        now = int(time.time())
        bucket_time = (now // step_seconds) * step_seconds
        
        key = f"{symbol}_{timeframe}"
        current = self._current_candles.get(key)
        
        if not current or current["time"] != bucket_time:
            # Create new candle bar
            current = {
                "symbol": symbol,
                "time": bucket_time,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
                "volume": random.randint(10, 100)
            }
            self._current_candles[key] = current
        else:
            # Update existing open candle bar
            current["high"] = round(max(current["high"], price), 2)
            current["low"] = round(min(current["low"], price), 2)
            current["close"] = round(price, 2)
            current["volume"] += random.randint(5, 50)
            
        return current


candle_aggregator = LiveCandleAggregator()
