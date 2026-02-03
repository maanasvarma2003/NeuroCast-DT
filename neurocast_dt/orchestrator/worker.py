from celery import Celery
import os
import torch
import numpy as np
from neurocast_dt.models.neurocast_model import NeuroCastDT

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery("neurocast_tasks", broker=REDIS_URL, backend=REDIS_URL)

# Initialize model once in worker
model = NeuroCastDT()

@celery_app.task(name="run_heavy_simulation")
def run_heavy_simulation(num_paths, horizon, r_emb_list, z_macro_list):
    """
    Long-running simulation task for large numbers of paths.
    """
    r_emb = torch.tensor(r_emb_list)
    z_macro = torch.tensor(z_macro_list)
    
    paths_tensor = model.generate_paths(r_emb, z_macro, horizon=horizon, num_paths=num_paths)
    
    # Process results
    base_price = 72000
    paths = []
    for i in range(num_paths):
        path_rets = paths_tensor[i].squeeze().tolist()
        path_prices = [base_price]
        for r in path_rets:
            path_prices.append(path_prices[-1] * (1 + r * 0.01))
        paths.append(path_prices)
        
    return paths
