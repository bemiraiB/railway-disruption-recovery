"""A small cost model evaluated in NumPy: standardise, then linear or MLP layers.

Purpose:
    Predict, for one feature vector, the expected final delay of every
    action (lower is better) without importing scikit-learn at run time, so
    a decision costs microseconds (ADR-0006). A linear model is the case of
    a single layer.

Inputs:
    Weight matrices ``W0..Wn`` and biases ``b0..bn`` (hidden layers use
    ReLU), the input mean and scale, and a feature vector or a batch.

Outputs:
    Predicted costs of shape ``(n_actions,)`` or ``(batch, n_actions)``.

Example:
    >>> model = CostModel.linear(weights, bias, mean, scale)
    >>> int(np.argmin(model.predict(features)))
    2
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class CostModel:
    """Feed-forward network over standardised features."""

    weights: tuple[FloatArray, ...]
    biases: tuple[FloatArray, ...]
    input_mean: FloatArray
    input_scale: FloatArray

    def __post_init__(self) -> None:
        if not self.weights or len(self.weights) != len(self.biases):
            raise ValueError("Need one bias per weight matrix and at least one layer")
        width = self.input_mean.shape[0]
        if self.input_scale.shape != (width,):
            raise ValueError("input_mean and input_scale must have the same length")
        for weight, bias in zip(self.weights, self.biases, strict=True):
            if weight.ndim != 2 or weight.shape[0] != width or bias.shape != (weight.shape[1],):
                raise ValueError("Layer shapes do not chain")
            width = weight.shape[1]

    @classmethod
    def from_layers(
        cls,
        layers: Sequence[tuple[FloatArray, FloatArray]],
        input_mean: FloatArray,
        input_scale: FloatArray,
    ) -> CostModel:
        """Build from ``(W, b)`` pairs, converting everything to ``float64``."""

        def as_float(array: FloatArray) -> FloatArray:
            return np.asarray(array, dtype=np.float64)

        return cls(
            tuple(as_float(w) for w, _ in layers),
            tuple(as_float(b) for _, b in layers),
            as_float(input_mean),
            np.where(as_float(input_scale) == 0, 1.0, as_float(input_scale)),
        )

    @property
    def num_features(self) -> int:
        """Length of the expected feature vector."""
        return int(self.input_mean.shape[0])

    @property
    def num_outputs(self) -> int:
        """Number of predicted costs (one per action)."""
        return int(self.weights[-1].shape[1])

    @property
    def kind(self) -> str:
        """``"linear"`` for one layer, otherwise ``"mlp"``."""
        return "linear" if len(self.weights) == 1 else "mlp"

    def predict(self, features: FloatArray) -> FloatArray:
        """Predicted cost of every action for one vector or a batch."""
        hidden = (np.asarray(features, dtype=np.float64) - self.input_mean) / self.input_scale
        last = len(self.weights) - 1
        for index, (weight, bias) in enumerate(zip(self.weights, self.biases, strict=True)):
            hidden = hidden @ weight + bias
            if index < last:
                hidden = np.maximum(hidden, 0.0)
        return hidden
