"""
bandwidth.py
------------

Implements Exponentially Weighted Moving Average (EWMA)
Bandwidth Estimator for Adaptive Bitrate Streaming.

Author: Hemanth Pattela
Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

from typing import Optional


class EWMABandwidthEstimator:
    """
    EWMA Bandwidth Estimator.

    Parameters
    ----------
    alpha : float
        EWMA smoothing factor.
        Higher alpha -> reacts faster.
        Lower alpha -> smoother prediction.

    reservation_factor : float
        Fraction of bandwidth reserved
        for network fluctuations.
    """

    def __init__(
        self,
        alpha: float = 0.3,
        reservation_factor: float = 0.10,
    ):

        if not (0 < alpha <= 1):
            raise ValueError("alpha must lie between 0 and 1.")

        if not (0 <= reservation_factor < 1):
            raise ValueError(
                "reservation_factor must be between 0 and 1."
            )

        self.alpha = alpha
        self.reservation_factor = reservation_factor

        self._estimate: Optional[float] = None

    # -----------------------------------------------------

    def update(self, measured_throughput: float) -> float:
        """
        Update EWMA estimate.

        Parameters
        ----------
        measured_throughput : float
            Measured bandwidth (Mbps)

        Returns
        -------
        float
            Updated bandwidth estimate.
        """
        print(f"[Bandwidth] Stage: Updating EWMA Estimate with {measured_throughput:.2f} Mbps...")
        if measured_throughput <= 0:
            raise ValueError(
                "Measured throughput must be positive."
            )

        if self._estimate is None:
            self._estimate = measured_throughput

        else:
            self._estimate = (
                self.alpha * measured_throughput
                + (1 - self.alpha) * self._estimate
            )

        return self._estimate

    # -----------------------------------------------------

    def get_estimated_bandwidth(self) -> float:
        """
        Returns current EWMA estimate.
        """

        if self._estimate is None:
            raise RuntimeError(
                "No bandwidth samples available."
            )

        return self._estimate

    # -----------------------------------------------------

    def get_effective_bandwidth(self) -> float:
        """
        Returns effective bandwidth after
        applying reservation factor.
        """
        print("[Bandwidth] Stage: Calculating Effective Bandwidth...")
        estimate = self.get_estimated_bandwidth()

        return estimate * (1 - self.reservation_factor)

    # -----------------------------------------------------

    def reset(self):
        """
        Reset estimator.
        """

        self._estimate = None

    # -----------------------------------------------------

    def __str__(self):

        if self._estimate is None:
            return "EWMA(Not Initialized)"

        return (
            f"Estimated={self._estimate:.2f} Mbps | "
            f"Effective={self.get_effective_bandwidth():.2f} Mbps"
        )


# ==========================================================
# Demo
# ==========================================================

if __name__ == "__main__":

    samples = [
        8.0,
        10.0,
        7.0,
        9.0,
        11.0,
        8.5
    ]

    estimator = EWMABandwidthEstimator(
        alpha=0.30,
        reservation_factor=0.10,
    )

    print("=" * 60)

    for bandwidth in samples:

        estimate = estimator.update(bandwidth)

        effective = estimator.get_effective_bandwidth()

        print(
            f"Measured : {bandwidth:.2f} Mbps"
        )

        print(
            f"Estimated: {estimate:.2f} Mbps"
        )

        print(
            f"Effective: {effective:.2f} Mbps"
        )

        print("-" * 60)