"""Compact tree format shared by the Python API and the browser.

All nodes of all trees sit in three parallel arrays. Trees are written in pre-order, so a
node's left child is always the next node and only the right child needs an index.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt

LEAF = -1


@dataclass(frozen=True, slots=True)
class Forest:
    """``right`` is the right child, ``value`` a split threshold or a leaf's output."""

    right: npt.NDArray[np.uint32]
    value: npt.NDArray[np.float32]
    feature: npt.NDArray[np.int8]
    roots: dict[str, list[int]]

    @classmethod
    def from_boosters(cls, boosters: Mapping[str, Any]) -> Forest:
        right: list[int] = []
        value: list[float] = []
        feature: list[int] = []

        def add(node: Mapping[str, Any]) -> None:
            index = len(right)
            right.append(0)
            if "leaf_value" in node:
                value.append(float(node["leaf_value"]))
                feature.append(LEAF)
                return
            if node["decision_type"] != "<=":
                raise ValueError(f"unsupported split {node['decision_type']}")
            value.append(_round_up(float(node["threshold"])))
            feature.append(int(node["split_feature"]))
            add(node["left_child"])
            right[index] = len(right)
            add(node["right_child"])

        roots: dict[str, list[int]] = {}
        for name, booster in boosters.items():
            roots[name] = []
            for tree in booster.dump_model()["tree_info"]:
                roots[name].append(len(right))
                add(tree["tree_structure"])
        return cls(
            np.array(right, dtype="<u4"),
            np.array(value, dtype="<f4"),
            np.array(feature, dtype="i1"),
            roots,
        )

    def predict(self, name: str, row: Sequence[float]) -> float:
        total = 0.0
        for root in self.roots[name]:
            node = root
            while (column := int(self.feature[node])) != LEAF:
                node = node + 1 if row[column] <= self.value[node] else int(self.right[node])
            total += float(self.value[node])
        return total

    def to_bytes(self) -> bytes:
        return self.right.tobytes() + self.value.tobytes() + self.feature.tobytes()

    @classmethod
    def from_bytes(cls, data: bytes, nodes: int, roots: Mapping[str, Sequence[int]]) -> Forest:
        if len(data) != nodes * 9:
            raise ValueError(f"expected {nodes * 9} bytes of trees, got {len(data)}")
        return cls(
            np.frombuffer(data, "<u4", nodes, 0),
            np.frombuffer(data, "<f4", nodes, nodes * 4),
            np.frombuffer(data, "i1", nodes, nodes * 8),
            {name: list(indexes) for name, indexes in roots.items()},
        )


def _round_up(threshold: float) -> float:
    """Nearest 32-bit float that is not below the threshold.

    LightGBM often splits a hair above a real value. Rounding down would send cars with
    exactly that value to the other branch.
    """
    small = np.float32(threshold)
    if float(small) < threshold:
        small = np.nextafter(small, np.float32(np.inf))
    return float(small)
