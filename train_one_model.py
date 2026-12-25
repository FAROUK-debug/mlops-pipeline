"""S4: what GitHub Actions runs on every push. Same clean, split and train steps as the DVC pipeline,
on the data version that `dvc pull` downloaded. Prints the accuracy in the logs."""
import pandas as pd

from src import ROOT, load_params
from src.data.preprocess import clean
from src.data.split import split
from src.train import train

if __name__ == "__main__":
    p = load_params()
    df = pd.read_csv(ROOT / "data" / "dataset.csv")
    train_df, test_df = split(clean(df, p["preprocess"]), p["split"])
    _, metrics = train(train_df, test_df, p["train"])
    print("rows", len(df), "columns", df.shape[1])
    print(metrics)
