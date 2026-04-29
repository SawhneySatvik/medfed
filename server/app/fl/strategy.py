"""FedAvg / FedProx aggregation strategies.

Both strategies use the same weighted-mean aggregation step
(`average_parameters`) — the difference is on the *client* side:
FedProx adds a proximal term during local training (handled in
`LocalClient.fit` via `proximal_mu`). The strategy here just records
which one was used and exposes the FedProx mu so the runner can
forward it to clients.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.fl.model import average_parameters

DEFAULT_FEDPROX_MU = 0.01


@dataclass(frozen=True)
class StrategyConfig:
    name: str  # "fedavg" | "fedprox"
    proximal_mu: float = 0.0


def make_strategy(name: str, fedprox_mu: float | None = None) -> StrategyConfig:
    name = name.lower()
    if name == "fedavg":
        return StrategyConfig(name="fedavg", proximal_mu=0.0)
    if name == "fedprox":
        mu = fedprox_mu if (fedprox_mu is not None and fedprox_mu > 0) else DEFAULT_FEDPROX_MU
        return StrategyConfig(name="fedprox", proximal_mu=mu)
    raise ValueError(f"Unknown FL strategy: {name}")


# Re-exported so `runner` can call a single function regardless of strategy.
aggregate = average_parameters
