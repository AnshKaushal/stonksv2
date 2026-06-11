import yfinance as yf
import pandas as pd
import json
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from pathlib import Path

from config import TIMEFRAMES, get_symbols, get_data_path, DEFAULT_TIMEFRAMES

CACHE_TTL_MINUTES = 5

class DataFetcher:
    def __init__(self, symbols=None):
        self.symbols = symbols or get_symbols()
        self.cache = {}

    def _cache_path(self, symbol, interval):
        return get_data_path(f"{symbol.replace('.', '_')}_{interval}.json")

    def _is_cache_fresh(self, path):
        if not path.exists():
            return False
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        age = datetime.now(timezone.utc) - mtime
        return age.total_seconds() < CACHE_TTL_MINUTES * 60

    def _to_serializable(self, df):
        if df is None or df.empty:
            return []
        df = df.reset_index()
        for col in df.select_dtypes(include=['datetime64', 'datetime64[ns]', 'datetimetz']).columns:
            df[col] = df[col].astype(str)
        for col in df.select_dtypes(include=['float64', 'float32']).columns:
            df[col] = df[col].round(4)
        for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
            if col in df.columns:
                df[col] = df[col].round(4)
        records = df.to_dict(orient='records')
        return records

    def load_cache(self, symbol, interval):
        path = self._cache_path(symbol, interval)
        if self._is_cache_fresh(path):
            try:
                with open(path) as f:
                    data = json.load(f)
                if data:
                    df = pd.DataFrame(data)
                    if 'Date' in df.columns:
                        df['Date'] = pd.to_datetime(df['Date'])
                        df.set_index('Date', inplace=True)
                    return df
            except (json.JSONDecodeError, KeyError):
                pass
        return None

    def save_cache(self, symbol, interval, df):
        records = self._to_serializable(df)
        if records:
            path = self._cache_path(symbol, interval)
            with open(path, 'w') as f:
                json.dump(records, f, indent=2)

    def fetch_single(self, symbol, interval="1d", period="1y"):
        cache_key = f"{symbol}_{interval}"
        if cache_key in self.cache:
            return self.cache[cache_key]

        cached = self.load_cache(symbol, interval)
        if cached is not None and not cached.empty:
            self.cache[cache_key] = cached
            return cached

        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(interval=interval, period=period)
            if df is not None and not df.empty:
                self.save_cache(symbol, interval, df)
                self.cache[cache_key] = df
                return df
        except Exception as e:
            pass
        return None

    def fetch_all_timeframes(self, symbol, timeframes=None):
        timeframes = timeframes or DEFAULT_TIMEFRAMES
        result = {}
        for tf in timeframes:
            cfg = TIMEFRAMES[tf]
            df = self.fetch_single(symbol, cfg["interval"], cfg["period"])
            if df is not None and not df.empty:
                result[tf] = df
        return result

    def fetch_universe(self, interval="1d", period="1y", max_workers=10):
        results = {}
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.fetch_single, sym, interval, period): sym for sym in self.symbols}
            for future in as_completed(futures):
                sym = futures[future]
                try:
                    df = future.result()
                    if df is not None and not df.empty:
                        results[sym] = df
                except Exception:
                    pass
        return results

    def clear_cache(self, symbol=None):
        if symbol:
            pattern = symbol.replace('.', '_')
            for f in get_data_path("").glob(f"{pattern}_*.json"):
                f.unlink()
        else:
            for f in get_data_path("").glob("*.json"):
                f.unlink()
        self.cache.clear()

    def get_last_updated(self):
        timestamps = []
        for f in get_data_path("").glob("*.json"):
            timestamps.append(datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc))
        if timestamps:
            return max(timestamps).isoformat()
        return None
