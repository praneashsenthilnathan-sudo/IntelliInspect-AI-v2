"""Helper script for Exploratory Data Analysis (EDA) on ai4i2020.csv."""

import os
import pandas as pd

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH = os.path.join(BASE_DIR, "datasets", "ai4i2020.csv")


def summarize_dataset():
    if not os.path.exists(DATA_PATH):
        print("Place ai4i2020.csv inside datasets/ to run data analysis.")
        return
    df = pd.read_csv(DATA_PATH)
    print("Shape:", df.shape)
    print("Failure distribution:
", df["Machine failure"].value_counts())


if __name__ == "__main__":
    summarize_dataset()
