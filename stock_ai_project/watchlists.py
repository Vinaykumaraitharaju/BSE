def get_nifty50_symbols():
    return [
        "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS",
        "AXISBANK.NS", "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS",
        "BEL.NS", "BHARTIARTL.NS", "CIPLA.NS", "COALINDIA.NS",
        "DRREDDY.NS", "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS",
        "HDFCBANK.NS", "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS",
        "HINDUNILVR.NS", "ICICIBANK.NS", "INDUSINDBK.NS", "INFY.NS",
        "ITC.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
        "M&M.NS", "MARUTI.NS", "NESTLEIND.NS", "NTPC.NS",
        "ONGC.NS", "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS",
        "SBIN.NS", "SHRIRAMFIN.NS", "SUNPHARMA.NS", "TATACONSUM.NS",
        "TATAMOTORS.NS", "TATASTEEL.NS", "TCS.NS", "TECHM.NS",
        "TITAN.NS", "TRENT.NS", "ULTRACEMCO.NS", "WIPRO.NS"
    ]


def get_banknifty_symbols():
    return [
        "HDFCBANK.NS",
        "ICICIBANK.NS",
        "KOTAKBANK.NS",
        "SBIN.NS",
        "AXISBANK.NS",
        "INDUSINDBK.NS",
        "BANKBARODA.NS",
        "PNB.NS",
        "FEDERALBNK.NS",
        "IDFCFIRSTB.NS"
    ]


def get_liquid_fo_symbols():
    return [
        "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS",
        "AXISBANK.NS", "KOTAKBANK.NS", "INFY.NS", "TCS.NS",
        "WIPRO.NS", "TECHM.NS", "HCLTECH.NS", "TATAMOTORS.NS",
        "M&M.NS", "MARUTI.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS",
        "ADANIENT.NS", "ADANIPORTS.NS", "JSWSTEEL.NS", "TATASTEEL.NS",
        "HINDALCO.NS", "LT.NS", "BHARTIARTL.NS", "ITC.NS",
        "SUNPHARMA.NS", "DRREDDY.NS", "NTPC.NS", "POWERGRID.NS",
        "COALINDIA.NS", "ONGC.NS"
    ]


SECTOR_WATCHLISTS = {
    "BANKING": [
        "HDFCBANK.NS", "ICICIBANK.NS", "KOTAKBANK.NS", "SBIN.NS",
        "AXISBANK.NS", "INDUSINDBK.NS", "BANKBARODA.NS", "PNB.NS"
    ],
    "IT": [
        "INFY.NS", "TCS.NS", "WIPRO.NS", "TECHM.NS", "HCLTECH.NS"
    ],
    "AUTO": [
        "TATAMOTORS.NS", "M&M.NS", "MARUTI.NS", "BAJAJ-AUTO.NS", "HEROMOTOCO.NS"
    ],
    "PHARMA": [
        "SUNPHARMA.NS", "DRREDDY.NS", "CIPLA.NS", "APOLLOHOSP.NS"
    ],
    "METAL": [
        "TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "COALINDIA.NS"
    ],
    "ENERGY": [
        "RELIANCE.NS", "ONGC.NS", "NTPC.NS", "POWERGRID.NS"
    ],
    "FMCG": [
        "HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "TATACONSUM.NS"
    ]
}

STOCK_TO_SECTOR = {
    "HDFCBANK.NS": "BANKING",
    "ICICIBANK.NS": "BANKING",
    "KOTAKBANK.NS": "BANKING",
    "SBIN.NS": "BANKING",
    "AXISBANK.NS": "BANKING",
    "INDUSINDBK.NS": "BANKING",
    "BANKBARODA.NS": "BANKING",
    "PNB.NS": "BANKING",
    "INFY.NS": "IT",
    "TCS.NS": "IT",
    "WIPRO.NS": "IT",
    "TECHM.NS": "IT",
    "HCLTECH.NS": "IT",
    "TATAMOTORS.NS": "AUTO",
    "M&M.NS": "AUTO",
    "MARUTI.NS": "AUTO",
    "BAJAJ-AUTO.NS": "AUTO",
    "HEROMOTOCO.NS": "AUTO",
    "SUNPHARMA.NS": "PHARMA",
    "DRREDDY.NS": "PHARMA",
    "CIPLA.NS": "PHARMA",
    "APOLLOHOSP.NS": "PHARMA",
    "TATASTEEL.NS": "METAL",
    "JSWSTEEL.NS": "METAL",
    "HINDALCO.NS": "METAL",
    "COALINDIA.NS": "METAL",
    "RELIANCE.NS": "ENERGY",
    "ONGC.NS": "ENERGY",
    "NTPC.NS": "ENERGY",
    "POWERGRID.NS": "ENERGY",
    "HINDUNILVR.NS": "FMCG",
    "ITC.NS": "FMCG",
    "NESTLEIND.NS": "FMCG",
    "TATACONSUM.NS": "FMCG"
}


def get_watchlist_by_name(name: str):
    name = name.strip().upper()

    if name == "NIFTY 50":
        return get_nifty50_symbols()

    if name == "BANKNIFTY":
        return get_banknifty_symbols()

    if name == "LIQUID F&O":
        return get_liquid_fo_symbols()

    return []


def get_sector_name_for_symbol(symbol: str) -> str:
    return STOCK_TO_SECTOR.get(symbol, "UNKNOWN")


def get_sector_symbols(symbol: str):
    sector = get_sector_name_for_symbol(symbol)
    return SECTOR_WATCHLISTS.get(sector, [])