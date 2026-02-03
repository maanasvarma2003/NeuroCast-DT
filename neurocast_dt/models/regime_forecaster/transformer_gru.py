import torch
import torch.nn as nn
import torch.nn.functional as F

class RegimeForecaster(nn.Module):
    def __init__(self, input_dim=512, hidden_dim=256, num_layers=2, num_regimes=4, horizon=5):
        super(RegimeForecaster, self).__init__()
        
        self.gru = nn.GRU(input_dim, hidden_dim, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_dim, num_regimes * horizon)
        self.horizon = horizon
        self.num_regimes = num_regimes

    def forward(self, z_sequence):
        # z_sequence: (batch, seq_len, input_dim)
        
        _, h_n = self.gru(z_sequence)
        # Use last hidden state
        out = self.fc(h_n[-1]) # (batch, num_regimes * horizon)
        
        # Reshape to (batch, horizon, num_regimes)
        out = out.view(-1, self.horizon, self.num_regimes)
        return F.softmax(out, dim=-1)

if __name__ == "__main__":
    forecaster = RegimeForecaster()
    z_seq = torch.randn(16, 20, 512)
    forecast = forecaster(z_seq)
    print(f"Regime forecast shape: {forecast.shape}") # (16, 5, 4)
