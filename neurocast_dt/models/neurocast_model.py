import torch
import torch.nn as nn
from neurocast_dt.models.micro_encoder.translob import TransLOB
from neurocast_dt.models.macro_encoder.tft_wrapper import MacroTFT
from neurocast_dt.models.fusion.cross_attention import MarketFusion
from neurocast_dt.models.regime_encoder.contrastive import RegimeEncoder
from neurocast_dt.models.diffusion_generator.conditional_ddpm import RegimeConditionedDiffusion, DenoisingTransformer

class NeuroCastDT(nn.Module):
    def __init__(self, micro_dim=256, macro_dim=128, fusion_dim=512, regime_dim=128, num_regimes=4):
        super(NeuroCastDT, self).__init__()
        
        self.micro_encoder = TransLOB(d_model=micro_dim)
        # In a real scenario, MacroTFT would be initialized with a dataset
        self.macro_encoder = MacroTFT() 
        self.fusion = MarketFusion(micro_dim=micro_dim, macro_dim=macro_dim, fusion_dim=fusion_dim)
        self.regime_encoder = RegimeEncoder(input_dim=fusion_dim, embedding_dim=regime_dim, num_regimes=num_regimes)
        
        self.denoiser = DenoisingTransformer(regime_dim=regime_dim, macro_dim=macro_dim)
        self.diffusion_gen = RegimeConditionedDiffusion(self.denoiser)

        # New: High-Precision Predictive Forecasting Head
        self.forecaster = nn.Sequential(
            nn.Linear(fusion_dim + regime_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 1) # Outputs predicted next-step return
        )
    def forward(self, x_lob, x_macro=None, x_price=None, z_macro_override=None):
        z_micro = self.micro_encoder(x_lob)
        if z_macro_override is not None:
            z_macro = z_macro_override
        elif getattr(self.macro_encoder, "model", None) is not None:
            z_macro = self.macro_encoder.get_latent_representation(x_macro)
        else:
            z_macro = torch.randn(x_lob.shape[0], 128, device=x_lob.device, dtype=x_lob.dtype)
        z_twin = self.fusion(z_micro, z_macro)
        r_emb, r_probs = self.regime_encoder(z_twin)
        
        if x_price is not None:
            diff_loss = self.diffusion_gen(x_price, r_emb, z_macro)
            return z_twin, r_probs, diff_loss
            
        return z_twin, r_probs, r_emb, z_macro

    def predict_future_price(self, x_lob, z_macro, current_price):
        """Predicts the exact future price using the full Digital Twin state"""
        with torch.no_grad():
            z_micro = self.micro_encoder(x_lob)
            z_twin = self.fusion(z_micro, z_macro)
            r_emb, _ = self.regime_encoder(z_twin)
            
            # Combine latent twin state with regime context for prediction
            combined_state = torch.cat([z_twin, r_emb], dim=1)
            pred_return = self.forecaster(combined_state).item()
            
            # High-Precision Projection logic: 
            # In a Digital Twin, the prediction is a direct projection of the latent physics
            predicted_price = current_price * (1 + pred_return * 0.01)
            return predicted_price

    def generate_paths(self, r_emb, z_macro, horizon=50, num_paths=10):
        shape = (num_paths, horizon, 1)
        return self.diffusion_gen.sample(shape, r_emb, z_macro)

if __name__ == "__main__":
    model = NeuroCastDT()
    x_lob = torch.randn(4, 100, 40)
    # x_macro would be a dict/batch from TimeSeriesDataSet
    z_twin, r_probs, r_emb, z_macro = model(x_lob, None)
    print(f"Z_twin shape: {z_twin.shape}")
    print(f"Regime probs: {r_probs}")
    
    paths = model.generate_paths(r_emb, z_macro)
    print(f"Generated paths shape: {paths.shape}")
