"""LocalClient — represents one hospital tenant in a federated round.

Mirrors Flower's `NumPyClient` interface (`fit` / `evaluate`) so we can
drop in `flwr` later if/when the FYP grader specifically asks for it.
For Phase 2D we run all clients in-process inside the coordinator's
thread — no Ray, no inter-process RPC.

Differential privacy: when `dp_noise_multiplier > 0`, after local
training each client computes the weight *delta* (new − global), clips
its global L2 norm to `dp_l2_clip`, adds Gaussian noise scaled by
`noise_multiplier × clip / num_examples`, and returns the noised delta
applied back onto the global weights. This is client-level (cross-silo)
DP — appropriate when each "client" is a hospital, not a person.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np

from app.fl import model as model_module

DEFAULT_DP_L2_CLIP = 1.0


class LocalClient:
    """Stateful per-hospital trainer.

    The model is constructed once and lives across rounds; on each round
    the runner calls `fit(global_params)` which (1) loads the global
    weights, (2) runs `local_epochs` of training on the client's data,
    (3) returns the updated weights + dataset size.
    """

    def __init__(
        self,
        hospital_id: int,
        X_train: np.ndarray,
        y_train: np.ndarray,
        X_val: np.ndarray,
        y_val: np.ndarray,
        *,
        local_epochs: int,
        learning_rate: float,
        batch_size: int,
        proximal_mu: float = 0.0,
        dp_noise_multiplier: float = 0.0,
        dp_l2_clip: float = DEFAULT_DP_L2_CLIP,
        dp_rng: np.random.Generator | None = None,
    ):
        self.hospital_id = hospital_id
        self.X_train = X_train
        self.y_train = y_train
        self.X_val = X_val
        self.y_val = y_val
        self.local_epochs = local_epochs
        self.learning_rate = learning_rate
        self.batch_size = batch_size
        self.proximal_mu = proximal_mu
        self.dp_noise_multiplier = float(dp_noise_multiplier or 0.0)
        self.dp_l2_clip = float(dp_l2_clip)
        self.dp_rng = dp_rng or np.random.default_rng()
        self.model = model_module.SeverityMLP()

    @property
    def num_train_examples(self) -> int:
        return int(len(self.y_train))

    def fit(
        self, global_params: Sequence[np.ndarray]
    ) -> Tuple[List[np.ndarray], int, dict]:
        model_module.set_parameters(self.model, global_params)
        last_loss = 0.0
        for _ in range(self.local_epochs):
            last_loss = model_module.train_one_epoch(
                self.model,
                self.X_train,
                self.y_train,
                learning_rate=self.learning_rate,
                batch_size=self.batch_size,
                proximal_mu=self.proximal_mu,
                global_params=global_params if self.proximal_mu > 0 else None,
            )
        new_params = model_module.get_parameters(self.model)
        info: dict = {"train_loss": float(last_loss)}
        if self.dp_noise_multiplier > 0:
            new_params, dp_info = self._apply_dp(global_params, new_params)
            info.update(dp_info)
        return new_params, self.num_train_examples, info

    # ── DP helpers ────────────────────────────────────────────────────

    def _apply_dp(
        self,
        global_params: Sequence[np.ndarray],
        new_params: Sequence[np.ndarray],
    ) -> Tuple[List[np.ndarray], dict]:
        """Clip the weight delta to dp_l2_clip + add Gaussian noise.

        Returns the noised parameters (global + clipped_delta + noise) and
        an info dict with noise_scale + an approximate epsilon estimate
        suitable for "DP epsilon shown to the user". This is *not* a
        rigorous accountant — for a tighter ε use Opacus' RDP accountant.
        """
        deltas = [np.asarray(n) - np.asarray(g) for g, n in zip(global_params, new_params)]
        l2 = float(np.sqrt(sum(float((d * d).sum()) for d in deltas)))
        clip_factor = min(1.0, self.dp_l2_clip / max(l2, 1e-12))
        clipped = [d * clip_factor for d in deltas]
        sigma = self.dp_noise_multiplier * self.dp_l2_clip
        noisy_deltas = [
            d + self.dp_rng.normal(0.0, sigma, size=d.shape).astype(d.dtype)
            for d in clipped
        ]
        noised_params = [
            np.asarray(g) + d for g, d in zip(global_params, noisy_deltas)
        ]
        # Toy ε proxy: smaller noise → larger ε. Calibrated so that
        # noise_multiplier=1 ≈ ε≈8 (loose budget), nm=4 ≈ ε≈2 (tight),
        # nm=8 ≈ ε≈1 (very tight). Useful for the UI; the FYP report
        # should swap in Opacus' get_epsilon() for the final numbers.
        epsilon_proxy = 8.0 / max(self.dp_noise_multiplier, 1e-6)
        return noised_params, {
            "dp_l2_pre_clip": l2,
            "dp_clip_factor": clip_factor,
            "dp_noise_sigma": sigma,
            "dp_epsilon_proxy": float(epsilon_proxy),
        }

    def evaluate(self, global_params: Sequence[np.ndarray]) -> dict:
        model_module.set_parameters(self.model, global_params)
        return model_module.evaluate(self.model, self.X_val, self.y_val)
