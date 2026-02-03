import pandas as pd
import dask.dataframe as dd
import pyarrow as pa
import pyarrow.parquet as pq
import numpy as np

class DataAligner:
    def __init__(self):
        pass

    def align_high_low_freq(self, high_freq_df, low_freq_df, time_col='timestamp'):
        """
        Align high-frequency LOB data with lower-frequency macro/news data.
        Uses forward fill for low-frequency data to match high-frequency timestamps.
        """
        print("Aligning data frequencies...")
        
        # Ensure timestamps are datetime
        high_freq_df[time_col] = pd.to_datetime(high_freq_df[time_col])
        low_freq_df[time_col] = pd.to_datetime(low_freq_df[time_col])
        
        # Merge on timestamp
        aligned_df = pd.merge_asof(
            high_freq_df.sort_values(time_col),
            low_freq_df.sort_values(time_col),
            on=time_col,
            direction='backward'
        )
        
        return aligned_df

    def save_to_parquet(self, df, path):
        table = pa.Table.from_pandas(df)
        pq.write_table(table, path)
        print(f"Saved aligned data to {path}")

    def load_with_dask(self, path):
        return dd.read_parquet(path)

if __name__ == "__main__":
    # Mock data for demonstration
    aligner = DataAligner()
    
    hf_times = pd.date_range(start="2024-01-01", periods=1000, freq="1s")
    hf_data = pd.DataFrame({
        'timestamp': hf_times,
        'bid_price': np.random.randn(1000) + 100,
        'ask_price': np.random.randn(1000) + 101
    })
    
    lf_times = pd.date_range(start="2024-01-01", periods=10, freq="100s")
    lf_data = pd.DataFrame({
        'timestamp': lf_times,
        'vix': np.random.randn(10) + 20,
        'sentiment': np.random.randn(10)
    })
    
    aligned = aligner.align_high_low_freq(hf_data, lf_data)
    print(f"Aligned data sample:\n{aligned.head()}")
