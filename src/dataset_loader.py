import pandas as pd
from pathlib import Path

# Dataset location
DATASET_PATH = Path("../2019-360dataset/Traces")


def load_trace(video_name, user_file):

    file_path = DATASET_PATH / video_name / user_file

    df = pd.read_csv(file_path, header=None)

    print("=" * 60)
    print("FILE :", file_path)
    print("=" * 60)

    print("\nShape:")
    print(df.shape)

    print("\nFirst 5 Rows")
    print(df.head())

    print("\nData Types")
    print(df.dtypes)

    print("\nStatistics")
    print(df.describe())

    return df


if __name__ == "__main__":

    df = load_trace(
        "0EUCC2",
        "0EUCC2_10.csv"
    )