"""Save and load a trained controller: ``model.npz`` plus ``model_card.json``.

Purpose:
    Keep the network weights and the facts needed to use them safely
    together: feature and action names, the trained budget range, each
    feature's training range, and provenance (labels hash, git commit). The
    loader refuses files whose shapes do not match their card.

Inputs:
    A :class:`CostModel`, a :class:`ModelCard`, per-feature min and max, and
    a directory.

Outputs:
    The two files on disk; :func:`load_model` returns a :class:`ModelBundle`
    or raises :class:`ModelLoadError`.

Example:
    >>> save_model("models/controller-v1", bundle)
    >>> load_model("models/controller-v1").card.model_kind
    'linear'
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from rail_recovery.core.model.mlp import CostModel

FloatArray = NDArray[np.float64]

MODEL_FILE = "model.npz"
CARD_FILE = "model_card.json"
CARD_SCHEMA_VERSION = 1


class ModelLoadError(ValueError):
    """The model files are missing, malformed or inconsistent."""


@dataclass(frozen=True)
class ModelCard:
    """Facts about a trained model (see the contracts page for each field)."""

    feature_schema_version: int
    feature_names: tuple[str, ...]
    action_names: tuple[str, ...]
    trained_budgets: tuple[float, ...]
    model_kind: str
    labels_sha256: str = ""
    git_commit: str = ""
    cv_offline_regret: float | None = None
    created: str = ""
    schema_version: int = CARD_SCHEMA_VERSION
    extra: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelBundle:
    """A model, its card and the training range of each feature."""

    model: CostModel
    card: ModelCard
    feature_min: FloatArray
    feature_max: FloatArray


def save_model(directory: str | Path, bundle: ModelBundle) -> Path:
    """Write ``model.npz`` and ``model_card.json`` into ``directory``."""
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    arrays: dict[str, FloatArray] = {
        "input_mean": bundle.model.input_mean,
        "input_scale": bundle.model.input_scale,
        "feature_min": np.asarray(bundle.feature_min, dtype=np.float64),
        "feature_max": np.asarray(bundle.feature_max, dtype=np.float64),
    }
    for index, (weight, bias) in enumerate(
        zip(bundle.model.weights, bundle.model.biases, strict=True)
    ):
        arrays[f"W{index}"] = weight
        arrays[f"b{index}"] = bias
    np.savez(target / MODEL_FILE, **arrays)
    card = asdict(bundle.card)
    (target / CARD_FILE).write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")
    return target


def load_model(directory: str | Path) -> ModelBundle:
    """Read a model written by :func:`save_model` and check it against its card."""
    source = Path(directory)
    try:
        raw = json.loads((source / CARD_FILE).read_text(encoding="utf-8"))
        with np.load(source / MODEL_FILE) as data:
            arrays = {key: data[key] for key in data.files}
    except (OSError, ValueError) as error:
        raise ModelLoadError(f"Cannot read model files in {source}: {error}") from error
    if raw.get("schema_version") != CARD_SCHEMA_VERSION:
        raise ModelLoadError(f"Unsupported model card schema in {source}")
    try:
        card = ModelCard(
            **{
                **raw,
                "feature_names": tuple(raw["feature_names"]),
                "action_names": tuple(raw["action_names"]),
                "trained_budgets": tuple(float(b) for b in raw["trained_budgets"]),
            }
        )
        layers: list[tuple[FloatArray, FloatArray]] = []
        while f"W{len(layers)}" in arrays:
            layers.append((arrays[f"W{len(layers)}"], arrays[f"b{len(layers)}"]))
        model = CostModel.from_layers(layers, arrays["input_mean"], arrays["input_scale"])
        bundle = ModelBundle(model, card, arrays["feature_min"], arrays["feature_max"])
    except (KeyError, TypeError, ValueError) as error:
        raise ModelLoadError(f"Malformed model in {source}: {error}") from error
    width = len(card.feature_names)
    if model.num_features != width or bundle.feature_min.shape != (width,):
        raise ModelLoadError("Model inputs do not match the card's feature names")
    if model.num_outputs != len(card.action_names):
        raise ModelLoadError("Model outputs do not match the card's action names")
    return bundle
