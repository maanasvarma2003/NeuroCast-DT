# Literature Review

### 1. Microstructure Modeling: DeepLOB (Zhang et al., 2019)
- **Contribution**: Demonstrated that CNN-LSTMs can effectively classify price movements from LOB data.
- **NeuroCast-DT Difference**: We replace the LSTM with a Transformer for better long-range temporal dependencies and add macro-conditioning via cross-attention.

### 2. Multi-Horizon Forecasting: Temporal Fusion Transformer (Lim et al., 2021)
- **Contribution**: Introduced an interpretable architecture for multi-horizon time series forecasting.
- **NeuroCast-DT Difference**: We use TFT as a *macro encoder* rather than the final output model. Its latent representations are fused with microstructure data to feed the regime-conditioned generator.

### 3. Regime Detection: HMM and Clustering
- **Traditional**: Hidden Markov Models have been the staple for regime switching in finance.
- **NeuroCast-DT Difference**: We utilize modern contrastive learning (InfoNCE), following recent trends in self-supervised representation learning (e.g., Chen et al., 2020), to discover regimes in an unsupervised, high-dimensional latent space.

### 4. Generative Modeling: Diffusion for Finance (2024-2025)
- **Emerging Trend**: Diffusion models (DDPM/LDM) are starting to replace GANs for financial synthetic data.
- **NeuroCast-DT Difference**: Implementation of *regime-conditioned* diffusion. Most current research focuses on unconditional or volatility-only conditioning; our model conditions on a multi-modal latent regime embedding.

### 5. Digital Twins in Finance (Review)
- **Status**: The concept of a "Digital Twin" is mature in manufacturing (Industry 4.0) but nascent in finance.
- **NeuroCast-DT Position**: One of the first implementations to treat an equity market (SENSEX) as a stateful, interactive digital twin capable of real-time microstructure replay (via ABIDES) and generative stress testing.
