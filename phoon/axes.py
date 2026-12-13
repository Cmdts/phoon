"""轴定义：每一维是一条 Axis。"""

from __future__ import annotations

from typing import Iterable


class Axis:
    """一条命名轴，支持按名字或整数下标解析。"""

    def __init__(self, name: str, values: Iterable):
        self.name = str(name)
        self.values = list(values)
        if not self.values:
            raise ValueError(f"轴 {self.name!r} 不能为空")

        self._index = {}
        for i, value in enumerate(self.values):
            if value in self._index:
                raise ValueError(f"轴 {self.name!r} 存在重复值: {value!r}")
            self._index[value] = i

    def resolve(self, key) -> int:
        """把名字或整数解析成轴内下标。整数支持负数。"""
        if isinstance(key, int) and not isinstance(key, bool):
            n = len(self.values)
            if not -n <= key < n:
                raise IndexError(
                    f"轴 {self.name!r} 索引越界: {key} (长度 {n})"
                )
            return key % n

        try:
            return self._index[key]
        except KeyError:
            raise KeyError(
                f"轴 {self.name!r} 中不存在 {key!r}，可选值: {self.values}"
            ) from None

    def __len__(self) -> int:
        return len(self.values)

    def __iter__(self):
        return iter(self.values)

    def __contains__(self, key) -> bool:
        return key in self._index

    def __repr__(self) -> str:
        return f"Axis({self.name!r}, {self.values!r})"
