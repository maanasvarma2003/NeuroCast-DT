# Patent Notes & Potential Claims

### Primary Patentable Claim: "Regime-Conditioned Latent Diffusion for Financial Market Simulation"
**Description**: A method for generating synthetic financial price paths by conditioning a denoising diffusion probabilistic model (DDPM) on a multi-modal latent regime embedding derived from the fusion of high-frequency microstructure and low-frequency macro signals.

### Claim 1: Multi-Modal Fusion for Market State Representation
- **Method**: Using a cross-attention mechanism to allow a high-frequency microstructure encoder (CNN-Transformer) to query a low-frequency macro encoder (TFT).
- **Novelty**: The combination of two vastly different temporal frequencies into a single, unified latent market state `Z_twin`.

### Claim 2: Self-Supervised Contrastive Regime Discovery
- **Method**: Applying InfoNCE loss to market latent states to discover and embed market regimes in a continuous vector space `r(t)`.
- **Novelty**: Removing the need for discrete, pre-defined regime labels (Bull/Bear) and instead learning a continuous representation of market "mood."

### Claim 3: Stateful Digital Twin Orchestration
- **Method**: A system architecture that maintains a persistent, continuously updated latent representation of a market and allows for "What-If" injection into that latent state.
- **Novelty**: The stateful nature of the system allows for more consistent simulations than stateless, one-off forecasting models.

### Claim 4: Integrated Microstructure-Macro Simulation Loop
- **Method**: The integration of a generative diffusion model with an agent-based simulator (ABIDES) to replay order executions under regime-conditioned synthetic paths.
- **Novelty**: Closing the loop between high-level price generation and low-level order matching in a single digital twin framework.

### Target Classification:
- **G06N 3/04**: Neural network models.
- **G06Q 40/04**: Exchange, e.g. stocks, commodities, options.
- **G06Q 40/06**: Investment, e.g. financial instruments, portfolio management.
