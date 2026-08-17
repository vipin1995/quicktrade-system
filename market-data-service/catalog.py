import csv
import urllib.request
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# Comprehensive built-in catalog of top NSE/BSE Equities (Fallback + Instant Start)
BUILTIN_STOCK_CATALOG: List[Dict[str, str]] = [
    # NIFTY 50 & Major Bluechips
    {"symbol": "RELIANCE", "name": "Reliance Industries Ltd", "sector": "Energy & Petrochemicals", "exchange": "NSE"},
    {"symbol": "TCS", "name": "Tata Consultancy Services Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "HDFCBANK", "name": "HDFC Bank Ltd", "sector": "Banking & Financials", "exchange": "NSE"},
    {"symbol": "INFY", "name": "Infosys Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "ICICIBANK", "name": "ICICI Bank Ltd", "sector": "Banking & Financials", "exchange": "NSE"},
    {"symbol": "BHARTIARTL", "name": "Bharti Airtel Ltd", "sector": "Telecommunications", "exchange": "NSE"},
    {"symbol": "SBIN", "name": "State Bank of India", "sector": "Banking & Financials", "exchange": "NSE"},
    {"symbol": "LTIM", "name": "LTIMindtree Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "ITC", "name": "ITC Ltd", "sector": "FMCG", "exchange": "NSE"},
    {"symbol": "HINDUNILVR", "name": "Hindustan Unilever Ltd", "sector": "FMCG", "exchange": "NSE"},
    {"symbol": "LARSEN", "name": "Larsen & Toubro Ltd", "sector": "Infrastructure & Engineering", "exchange": "NSE"},
    {"symbol": "KOTAKBANK", "name": "Kotak Mahindra Bank Ltd", "sector": "Banking & Financials", "exchange": "NSE"},
    {"symbol": "AXISBANK", "name": "Axis Bank Ltd", "sector": "Banking & Financials", "exchange": "NSE"},
    {"symbol": "HCLTECH", "name": "HCL Technologies Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "TATAMOTORS", "name": "Tata Motors Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "SUNPHARMA", "name": "Sun Pharmaceutical Industries Ltd", "sector": "Pharmaceuticals", "exchange": "NSE"},
    {"symbol": "NTPC", "name": "NTPC Ltd", "sector": "Power & Energy", "exchange": "NSE"},
    {"symbol": "MARUTI", "name": "Maruti Suzuki India Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "POWERGRID", "name": "Power Grid Corporation of India Ltd", "sector": "Power & Energy", "exchange": "NSE"},
    {"symbol": "ONGC", "name": "Oil & Natural Gas Corporation Ltd", "sector": "Energy & Oil", "exchange": "NSE"},
    {"symbol": "TITAN", "name": "Titan Company Ltd", "sector": "Consumer Goods & Retail", "exchange": "NSE"},
    {"symbol": "BAJFINANCE", "name": "Bajaj Finance Ltd", "sector": "Financial Services", "exchange": "NSE"},
    {"symbol": "ADANIENT", "name": "Adani Enterprises Ltd", "sector": "Metals & Mining", "exchange": "NSE"},
    {"symbol": "ULTRACEMCO", "name": "UltraTech Cement Ltd", "sector": "Cement & Building Materials", "exchange": "NSE"},
    {"symbol": "ASIANPAINT", "name": "Asian Paints Ltd", "sector": "Consumer Durables", "exchange": "NSE"},
    {"symbol": "COALINDIA", "name": "Coal India Ltd", "sector": "Mining & Energy", "exchange": "NSE"},
    {"symbol": "TATASTEEL", "name": "Tata Steel Ltd", "sector": "Metals & Steel", "exchange": "NSE"},
    {"symbol": "JSWSTEEL", "name": "JSW Steel Ltd", "sector": "Metals & Steel", "exchange": "NSE"},
    {"symbol": "ADANIPORTS", "name": "Adani Ports and Special Economic Zone Ltd", "sector": "Infrastructure & Ports", "exchange": "NSE"},
    {"symbol": "TRENT", "name": "Trent Ltd", "sector": "Retail", "exchange": "NSE"},
    {"symbol": "GRASIM", "name": "Grasim Industries Ltd", "sector": "Textiles & Cement", "exchange": "NSE"},
    {"symbol": "TECHM", "name": "Tech Mahindra Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "HDFCLIFE", "name": "HDFC Life Insurance Company Ltd", "sector": "Insurance", "exchange": "NSE"},
    {"symbol": "CIPLA", "name": "Cipla Ltd", "sector": "Pharmaceuticals", "exchange": "NSE"},
    {"symbol": "EICHERMOT", "name": "Eicher Motors Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "M&M", "name": "Mahindra & Mahindra Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "BRITANNIA", "name": "Britannia Industries Ltd", "sector": "FMCG", "exchange": "NSE"},
    {"symbol": "WIPRO", "name": "Wipro Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "SHRIRAMFIN", "name": "Shriram Finance Ltd", "sector": "Financial Services", "exchange": "NSE"},
    {"symbol": "NESTLEIND", "name": "Nestle India Ltd", "sector": "FMCG", "exchange": "NSE"},
    {"symbol": "INDUSINDBK", "name": "IndusInd Bank Ltd", "sector": "Banking & Financials", "exchange": "NSE"},
    {"symbol": "TATACONSUM", "name": "Tata Consumer Products Ltd", "sector": "FMCG", "exchange": "NSE"},
    {"symbol": "DIVISLAB", "name": "Divi's Laboratories Ltd", "sector": "Pharmaceuticals", "exchange": "NSE"},
    {"symbol": "APOLLOHOSP", "name": "Apollo Hospitals Enterprise Ltd", "sector": "Healthcare", "exchange": "NSE"},
    {"symbol": "BAJAJ-AUTO", "name": "Bajaj Auto Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "DRREDDY", "name": "Dr. Reddy's Laboratories Ltd", "sector": "Pharmaceuticals", "exchange": "NSE"},
    {"symbol": "SBILIFE", "name": "SBI Life Insurance Company Ltd", "sector": "Insurance", "exchange": "NSE"},
    {"symbol": "HEROMOTOCO", "name": "Hero MotoCorp Ltd", "sector": "Automobiles", "exchange": "NSE"},
    {"symbol": "BEL", "name": "Bharat Electronics Ltd", "sector": "Defense & Electronics", "exchange": "NSE"},
    {"symbol": "HINDALCO", "name": "Hindalco Industries Ltd", "sector": "Metals & Aluminum", "exchange": "NSE"},

    # Popular Midcap / Growth Stocks
    {"symbol": "ZOMATO", "name": "Zomato Ltd", "sector": "Consumer Internet & Tech", "exchange": "NSE"},
    {"symbol": "PAYTM", "name": "One97 Communications Ltd (Paytm)", "sector": "Fintech", "exchange": "NSE"},
    {"symbol": "JIOFIN", "name": "Jio Financial Services Ltd", "sector": "Financial Services", "exchange": "NSE"},
    {"symbol": "POLICYBZR", "name": "PB Fintech Ltd (PolicyBazaar)", "sector": "Fintech", "exchange": "NSE"},
    {"symbol": "DELHIVERY", "name": "Delhivery Ltd", "sector": "Logistics & Supply Chain", "exchange": "NSE"},
    {"symbol": "NYKAA", "name": "FSN E-Commerce Ventures Ltd (Nykaa)", "sector": "E-Commerce", "exchange": "NSE"},
    {"symbol": "IRCTC", "name": "Indian Railway Catering and Tourism Corp Ltd", "sector": "Services & Tourism", "exchange": "NSE"},
    {"symbol": "HAL", "name": "Hindustan Aeronautics Ltd", "sector": "Defense & Aerospace", "exchange": "NSE"},
    {"symbol": "RECLTD", "name": "REC Ltd", "sector": "Financial Services", "exchange": "NSE"},
    {"symbol": "PFC", "name": "Power Finance Corporation Ltd", "sector": "Financial Services", "exchange": "NSE"},
    {"symbol": "BHEL", "name": "Bharat Heavy Electricals Ltd", "sector": "Capital Goods", "exchange": "NSE"},
    {"symbol": "IOC", "name": "Indian Oil Corporation Ltd", "sector": "Energy & Oil", "exchange": "NSE"},
    {"symbol": "BPCL", "name": "Bharat Petroleum Corporation Ltd", "sector": "Energy & Oil", "exchange": "NSE"},
    {"symbol": "GAIL", "name": "GAIL (India) Ltd", "sector": "Gas Utilities", "exchange": "NSE"},
    {"symbol": "DLF", "name": "DLF Ltd", "sector": "Real Estate", "exchange": "NSE"},
    {"symbol": "LODHA", "name": "Macrotech Developers Ltd (Lodha)", "sector": "Real Estate", "exchange": "NSE"},
    {"symbol": "GODREJPROP", "name": "Godrej Properties Ltd", "sector": "Real Estate", "exchange": "NSE"},
    {"symbol": "PIDILITIND", "name": "Pidilite Industries Ltd", "sector": "Chemicals", "exchange": "NSE"},
    {"symbol": "SIEMENS", "name": "Siemens Ltd", "sector": "Capital Goods & Tech", "exchange": "NSE"},
    {"symbol": "ABB", "name": "ABB India Ltd", "sector": "Capital Goods & Tech", "exchange": "NSE"},
    {"symbol": "TATAELXSI", "name": "Tata Elxsi Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "PERSISTENT", "name": "Persistent Systems Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "COFORGE", "name": "Coforge Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "MPHASIS", "name": "Mphasis Ltd", "sector": "Information Technology", "exchange": "NSE"},
    {"symbol": "VEDL", "name": "Vedanta Ltd", "sector": "Metals & Mining", "exchange": "NSE"},
    {"symbol": "TATACHEM", "name": "Tata Chemicals Ltd", "sector": "Chemicals", "exchange": "NSE"},
    {"symbol": "TATAPOWER", "name": "Tata Power Company Ltd", "sector": "Power & Energy", "exchange": "NSE"},
    {"symbol": "SUZLON", "name": "Suzlon Energy Ltd", "sector": "Renewable Energy", "exchange": "NSE"},
    {"symbol": "ADANIPOWER", "name": "Adani Power Ltd", "sector": "Power & Energy", "exchange": "NSE"},
    {"symbol": "ADANIGREEN", "name": "Adani Green Energy Ltd", "sector": "Renewable Energy", "exchange": "NSE"},

    # Indices
    {"symbol": "NIFTY_50", "name": "Nifty 50 Index", "sector": "Index", "exchange": "NSE"},
    {"symbol": "NIFTY_BANK", "name": "Nifty Bank Index", "sector": "Index", "exchange": "NSE"},
    {"symbol": "NIFTY_NEXT_50", "name": "Nifty Next 50 Index", "sector": "Index", "exchange": "NSE"},
    {"symbol": "NIFTY_MIDCAP_50", "name": "Nifty Midcap 50 Index", "sector": "Index", "exchange": "NSE"},
    {"symbol": "BSE_SENSEX", "name": "BSE Sensex Index", "sector": "Index", "exchange": "BSE"}
]


class StockCatalogManager:
    """
    Manages the complete catalog of NSE/BSE stock symbols.
    Initializes with built-in master list and attempts to update from official NSE equity CSV.
    """
    def __init__(self):
        self._catalog: Dict[str, Dict[str, str]] = {}
        # Pre-populate built-in stocks
        for stock in BUILTIN_STOCK_CATALOG:
            self._catalog[stock["symbol"]] = stock

    def load_catalog(self):
        """Attempts to sync latest equity list from official NSE archives"""
        logger.info(f"Loaded built-in catalog with {len(self._catalog)} stocks.")
        try:
            url = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"
            req = urllib.request.Request(
                url, 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                lines = [line.decode('utf-8') for line in response.readlines()]
                reader = csv.DictReader(lines)
                count = 0
                for row in reader:
                    symbol = row.get('SYMBOL', '').strip().upper()
                    name = row.get('NAME OF COMPANY', '').strip()
                    series = row.get(' SERIES', '').strip()
                    isin = row.get(' ISIN NUMBER', '').strip()
                    
                    if symbol and series == 'EQ':
                        self._catalog[symbol] = {
                            "symbol": symbol,
                            "name": name,
                            "sector": "Equity Share",
                            "exchange": "NSE",
                            "isin": isin
                        }
                        count += 1
                logger.info(f"Successfully loaded {count} live equities from NSE EQUITY_L.csv")
        except Exception as e:
            logger.warning(f"Could not download live NSE EQUITY_L.csv ({e}). Using built-in stock catalog.")

    def search(self, query: str, limit: int = 20) -> List[Dict[str, str]]:
        """Search stocks by symbol or company name with prefix & substring matching"""
        if not query:
            return list(self._catalog.values())[:limit]

        query = query.upper().strip()
        matches = []
        
        # Exact prefix match on symbol first
        for symbol, stock in self._catalog.items():
            if symbol.startswith(query):
                matches.append(stock)
                if len(matches) >= limit:
                    return matches
                    
        # Substring match on symbol or company name
        for symbol, stock in self._catalog.items():
            if stock not in matches:
                if query in symbol or query in stock["name"].upper():
                    matches.append(stock)
                    if len(matches) >= limit:
                        return matches
                        
        return matches

    def get_stock(self, symbol: str) -> Dict[str, str]:
        symbol = symbol.upper().strip()
        return self._catalog.get(symbol, {
            "symbol": symbol,
            "name": f"{symbol} Stock",
            "sector": "Equity",
            "exchange": "NSE"
        })

    def get_all_symbols(self) -> List[str]:
        return list(self._catalog.keys())


# Singleton instance
catalog_manager = StockCatalogManager()
