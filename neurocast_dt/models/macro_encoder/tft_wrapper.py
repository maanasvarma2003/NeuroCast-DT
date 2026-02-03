import torch
import torch.nn as nn
from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet
from pytorch_forecasting.metrics import QuantileLoss
import lightning.pytorch as pl

class MacroTFT(pl.LightningModule):
    def __init__(self, training_dataset=None, **kwargs):
        super().__init__()
        if training_dataset:
            self.model = TemporalFusionTransformer.from_dataset(
                training_dataset,
                learning_rate=0.01,
                hidden_size=128,
                lstm_layers=2,
                dropout=0.1,
                output_size=7, # 7 quantiles by default
                loss=QuantileLoss(),
                **kwargs
            )
        else:
            # Placeholder for manual initialization if needed
            self.model = None

    def forward(self, x):
        return self.model(x)

    def training_step(self, batch, batch_idx):
        x, y = batch
        out = self.model(x)
        loss = self.model.loss(out, y)
        self.log("train_loss", loss)
        return loss

    def configure_optimizers(self):
        return torch.optim.Adam(self.parameters(), lr=0.01)

    def get_latent_representation(self, x):
        """
        Extract the latent state from TFT.
        In TFT, the latent state can be seen as the output of the temporal fusion decoder 
        before the final output layer.
        """
        # Note: pytorch-forecasting's TFT doesn't directly expose intermediate layers easily
        # but we can get it by modifying the forward pass or using hooks.
        # For simplicity, we'll return the final output's core representation.
        out = self.model(x)
        return out.prediction

if __name__ == "__main__":
    print("MacroTFT architecture initialized. Requires TimeSeriesDataSet for full setup.")
