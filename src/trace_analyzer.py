"""
trace_analyzer.py
-----------------

Analyzes a viewport trace from the 360° dataset.

This module helps us understand the raw data before
building the heatmap generation module.

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

from pathlib import Path

import pandas as pd


# ==========================================================
# Dataset Location
# ==========================================================

DATASET_PATH = Path("../2019-360dataset/Traces")


# ==========================================================
# Trace Analyzer
# ==========================================================

class TraceAnalyzer:

    def __init__(self, video_name: str, user_file: str):

        self.video_name = video_name
        self.user_file = user_file

        self.file_path = (
            DATASET_PATH /
            video_name /
            user_file
        )

        self.df = None

    # ------------------------------------------------------

    def load(self):

        self.df = pd.read_csv(
            self.file_path,
            header=None
        )

    # ------------------------------------------------------

    def basic_info(self):

        print("=" * 60)
        print("TRACE INFORMATION")
        print("=" * 60)

        print(f"\nFile : {self.file_path}")

        print("\nRows :", len(self.df))
        print("Columns :", len(self.df.columns))

        print("\nFirst Five Rows\n")
        print(self.df.head())

    # ------------------------------------------------------

    def xyz_statistics(self):

        print("\n")
        print("=" * 60)
        print("XYZ VIEW DIRECTION")
        print("=" * 60)

        x = self.df.iloc[:, 5]
        y = self.df.iloc[:, 6]
        z = self.df.iloc[:, 7]

        xyz = pd.DataFrame({
            "X": x,
            "Y": y,
            "Z": z
        })

        print(xyz.describe())

    # ------------------------------------------------------

    def timestamp_statistics(self):

        print("\n")
        print("=" * 60)
        print("TIME")
        print("=" * 60)

        time = self.df.iloc[:, 1]

        print(time.describe())

    # ------------------------------------------------------

    def run(self):

        self.load()

        self.basic_info()

        self.timestamp_statistics()

        self.xyz_statistics()


# ==========================================================
# Demo
# ==========================================================

if __name__ == "__main__":

    analyzer = TraceAnalyzer(

        video_name="0EUCC2",

        user_file="0EUCC2_10.csv"

    )

    analyzer.run()