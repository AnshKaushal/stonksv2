import pandas as pd
import numpy as np
from config import TIMEFRAMES

class MultiTimeframeBuilder:
    @staticmethod
    def resample_to_tf(daily_df, tf_name, interval_minutes):
        if daily_df is None or daily_df.empty:
            return None

        df = daily_df.copy()
        if 'Date' not in df.columns and not isinstance(df.index, pd.DatetimeIndex):
            return None

        if not isinstance(df.index, pd.DatetimeIndex):
            df['Date'] = pd.to_datetime(df['Date'])
            df = df.set_index('Date')

        df = df.sort_index()
        df = df[~df.index.duplicated(keep='first')]

        ohlc_dict = {
            'Open': 'first',
            'High': 'max',
            'Low': 'min',
            'Close': 'last',
            'Volume': 'sum',
        }
        cols = [c for c in ohlc_dict if c in df.columns]
        ohlc = {c: ohlc_dict[c] for c in cols}

        resampled = df.resample(f'{interval_minutes}min').agg(ohlc)
        resampled = resampled.dropna(subset=['Open', 'Close'])
        resampled = resampled[resampled['Volume'] > 0] if 'Volume' in resampled.columns else resampled

        return resampled if not resampled.empty else None

    @staticmethod
    def build_all_timeframes(df_1d):
        if df_1d is None or df_1d.empty:
            return {}

        df_1d = df_1d.copy()
        if not isinstance(df_1d.index, pd.DatetimeIndex):
            if 'Date' in df_1d.columns:
                df_1d['Date'] = pd.to_datetime(df_1d['Date'])
                df_1d = df_1d.set_index('Date')
            else:
                df_1d = df_1d.reset_index()
                if 'index' in df_1d.columns:
                    df_1d['index'] = pd.to_datetime(df_1d['index'])
                    df_1d = df_1d.set_index('index')

        df_1d = df_1d.sort_index()
        df_1d = df_1d[~df_1d.index.duplicated(keep='first')]
        result = {"1d": df_1d}

        resampling = {
            "30m": 30,
            "1h": 60,
            "4h": 240,
        }

        for tf_name, minutes in resampling.items():
            tf_df = MultiTimeframeBuilder.resample_to_tf(df_1d, tf_name, minutes)
            if tf_df is not None and len(tf_df) > 10:
                result[tf_name] = tf_df

        if len(df_1d) >= 5:
            weekly = df_1d.resample('W').agg({
                'Open': 'first', 'High': 'max', 'Low': 'min',
                'Close': 'last', 'Volume': 'sum',
            }).dropna(subset=['Open', 'Close'])
            if not weekly.empty:
                result["1w"] = weekly

        if len(df_1d) >= 20:
            monthly = df_1d.resample('ME').agg({
                'Open': 'first', 'High': 'max', 'Low': 'min',
                'Close': 'last', 'Volume': 'sum',
            }).dropna(subset=['Open', 'Close'])
            if not monthly.empty:
                result["1M"] = monthly

        return result
