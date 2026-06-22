"""Compact reproduction of the WebExplor core algorithm."""

from .canonical_recorder import CanonicalMainTableRecorder
from .core import WebExplor, WebExplorConfig
from .envs import ToyWebEnvironment

__all__ = [
    "CanonicalMainTableRecorder",
    "ToyWebEnvironment",
    "WebExplor",
    "WebExplorConfig",
]
