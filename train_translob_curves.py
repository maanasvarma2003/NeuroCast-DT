import torch
import torch.nn as nn
import torch.optim as optim
import plotext as plt
import sys
import os
import io
from datetime import datetime

# Fix Windows terminal Unicode (cp1252 → utf-8)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Ensure neurocast_dt can be imported
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from neurocast_dt.models.micro_encoder.translob import TransLOB

class TransLOBClassifier(nn.Module):
    def __init__(self):
        super(TransLOBClassifier, self).__init__()
        self.encoder = TransLOB(dropout=0.1)
        self.fc = nn.Linear(self.encoder.latent_dim, 2)
        
    def forward(self, x):
        z = self.encoder(x)
        return self.fc(z)

def generate_synthetic_data(num_samples, window_size=100, features=40):
    # Create a simpler linear pattern that the model can learn quickly to show a curve
    X = torch.randn(num_samples, window_size, features)
    # Focus on the 'trend' of the first feature
    trends = torch.linspace(0, 1, window_size).repeat(num_samples, 1)
    X[:, :, 0] += trends * (torch.randint(0, 2, (num_samples, 1)).float() * 2 - 1)
    y = (X[:, :, 0].mean(dim=1) > 0).long()
    return X, y

def main():
    print("🚀 Initializing NeuroCast Visual Engine (TransLOB)...")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    model = TransLOBClassifier().to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    
    # Generate data with a clear trend
    X_train, y_train = generate_synthetic_data(256)
    X_val, y_val = generate_synthetic_data(128)
    
    X_train, y_train = X_train.to(device), y_train.to(device)
    X_val, y_val = X_val.to(device), y_val.to(device)
    
    epochs = 20
    train_losses, val_losses = [], []
    train_accs, val_accs = [], []
    
    print(f"📊 Training TransLOB on {device}...")
    
    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        outputs = model(X_train)
        loss = criterion(outputs, y_train)
        loss.backward()
        optimizer.step()
        
        train_losses.append(loss.item())
        preds = torch.argmax(outputs, dim=1)
        acc = (preds == y_train).float().mean().item()
        train_accs.append(acc)
        
        model.eval()
        with torch.no_grad():
            val_out = model(X_val)
            v_loss = criterion(val_out, y_val).item()
            v_acc = (torch.argmax(val_out, dim=1) == y_val).float().mean().item()
            val_losses.append(v_loss)
            val_accs.append(v_acc)
            
        if (epoch + 1) % 10 == 0:
            print(f"   [Epoch {epoch+1:02d}] Loss: {loss.item():.4f} | Acc: {acc:.2%}")

    print("\n" + "═"*80)
    print(" 📈 GENERATING TRANS-LOB PERFORMANCE DIAGRAMS")
    print("═"*80 + "\n")
    
    epochs_list = list(range(1, epochs + 1))

    # Configure plotext for high-density "diagram" mode
    # Using 'braille' markers creates much smoother visual lines/curves
    
    plt.clear_color()
    plt.clf()
    plt.plotsize(110, 35)
    plt.title("▌ DIAGRAM 1: TRAIN vs VAL LOSS (CONVERGENCE CURVE)")
    plt.plot(epochs_list, train_losses, label="TRAIN LOSS", color="red", marker="braille")
    plt.plot(epochs_list, val_losses, label="VAL LOSS", color="yellow", marker="braille")
    plt.xlabel("Training Epochs")
    plt.ylabel("Cross-Entropy Loss")
    plt.grid(True)
    plt.theme("matrix") # Matrix/High-vis theme
    plt.show()

    print("\n" + "─"*110 + "\n")

    plt.clf()
    plt.plotsize(110, 35)
    plt.title("▌ DIAGRAM 2: CLASSIFICATION ACCURACY (%)")
    plt.plot(epochs_list, [a * 100 for a in train_accs], label="TRAIN ACC %", color="cyan", marker="braille")
    plt.plot(epochs_list, [a * 100 for a in val_accs], label="VAL ACC %", color="green", marker="braille")
    plt.xlabel("Training Epochs")
    plt.ylabel("Accuracy Percentage (%)")
    plt.ylim(0, 105)
    plt.grid(True)
    plt.theme("matrix")
    plt.show()

    print("\n" + "═"*80)
    print(f" Final Train Accuracy: {train_accs[-1]:.2%}")
    print(f" Final Val Accuracy:   {val_accs[-1]:.2%}")
    print("═"*80 + "\n")

    # Save metrics for the Dashboard to display
    import json
    metrics = {
        "epochs": epochs_list,
        "train_loss": train_losses,
        "val_loss": val_losses,
        "train_acc": [a * 100 for a in train_accs],
        "val_acc": [a * 100 for a in val_accs],
        "timestamp": datetime.now().isoformat()
    }
    with open("neurocast_dt/dashboard/model_metrics.json", "w") as f:
        json.dump(metrics, f)
    print(f"✅ Metrics saved to neurocast_dt/dashboard/model_metrics.json")

    # ── SUMMARY TABLE ───────────────────────────────────────────────────────
    print("\n" + "="*65)
    print(f"  {'Metric':<25} {'Train (final)':>16} {'Val (final)':>16}")
    print("="*65)
    print(f"  {'Cross-Entropy Loss':<25} {train_losses[-1]:>16.4f} {val_losses[-1]:>16.4f}")
    print(f"  {'Accuracy':<25} {train_accs[-1]*100:>15.2f}% {val_accs[-1]*100:>15.2f}%")
    print("="*65)
    print("  TransLOB (CNN-Transformer) training & validation complete.")
    print("="*65 + "\n")


if __name__ == "__main__":
    main()
