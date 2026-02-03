import os
import kagglehub
import pandas as pd
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader

class FI2010Loader:
    def __init__(self, data_path=None):
        if data_path is None:
            print("Downloading FI-2010 dataset...")
            self.data_path = kagglehub.dataset_download("ulfricirons/fi-2010")
        else:
            self.data_path = data_path
        print(f"Dataset path: {self.data_path}")

    def load_data(self, train=True):
        # FI-2010 usually has train and test splits in .txt or .csv
        # Based on typical FI-2010 structure
        files = [f for f in os.listdir(self.data_path) if f.endswith('.txt') or f.endswith('.csv')]
        print(f"Found files: {files}")
        
        # In a real FI-2010 scenario, files are organized by day or split
        # We will load and concatenate them
        all_data = []
        for file in sorted(files):
            file_path = os.path.join(self.data_path, file)
            try:
                # FI-2010 is space-separated with no header
                df = pd.read_csv(file_path, sep='\s+', engine='python', header=None)
                all_data.append(df)
            except Exception as e:
                print(f"Error loading {file}: {e}")
        
        if not all_data:
            print("No data found in directory.")
            return None
            
        combined_df = pd.concat(all_data, ignore_index=True)
        print(f"Combined data shape: {combined_df.shape}")
        return combined_df

class FI2010Dataset(Dataset):
    def __init__(self, data, window_size=100, prediction_horizon=10):
        self.data = data
        self.window_size = window_size
        self.prediction_horizon = prediction_horizon
        
        # LOB features are typically first 40 columns (10 levels * 4 fields)
        self.features = data.iloc[:, :40].values
        # Labels are typically in the last few columns
        self.labels = data.iloc[:, -5:].values # Adjust based on actual FI-2010 labels

    def __len__(self):
        return len(self.features) - self.window_size - self.prediction_horizon

    def __getitem__(self, idx):
        x = self.features[idx : idx + self.window_size]
        # Label for the end of the window + horizon
        y = self.labels[idx + self.window_size + self.prediction_horizon - 1]
        
        return torch.FloatTensor(x), torch.LongTensor(y)

if __name__ == "__main__":
    loader = FI2010Loader()
    data = loader.load_data()
    if data is not None:
        print(f"Loaded data shape: {data.shape}")
        dataset = FI2010Dataset(data)
        dataloader = DataLoader(dataset, batch_size=32, shuffle=True)
        print(f"Dataset size: {len(dataset)}")
