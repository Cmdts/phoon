"""phoon 核心：四维时空调用网格。

过去、现在、未来不是需要依次等待的执行顺序，而是网格中的坐标。
所有格子在 :class:`Phoon` 构造时即已存在，可随时被调用；
``call_all`` / ``call_all_async`` 可以一次性触发全部格子。
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable, Iterator, Optional

from .axes import Axis


# ----------------------------------------------------------------------------
# 默认轴
# ----------------------------------------------------------------------------

DEFAULT_ERAS = ("past", "present", "future")
DEFAULT_MOMENTS = ("early", "mid", "late")
DEFAULT_CATEGORIES = ("data", "event")
DEFAULT_ENTITIES = ("A", "B")

# 标准时代下，三个时刻相对当前时间的天数偏移。
DEFAULT_DAY_OFFSETS = {
    "past": (-30, -15, -1),
    "present": (-1, 0, 1),
    "future": (1, 15, 30),
}


def _value(value: Any) -> Any:
    """取枚举的原始值；普通对象保持不变。"""
    return getattr(value, "value", value)


# ----------------------------------------------------------------------------
# 坐标
# ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Coord:
    """一个格子的坐标：四维名字 + 具体时刻。"""

    era: str
    moment: str
    category: str
    entity: str
    when: datetime

    def as_dict(self) -> dict:
        return {
            "era": self.era,
            "moment": self.moment,
            "category": self.category,
            "entity": self.entity,
            "when": self.when.isoformat(),
        }

    def __str__(self) -> str:
        return (
            f"{self.era}.{self.moment}.{self.category}.{self.entity}"
            f"@{self.when:%Y-%m-%d %H:%M:%S}"
        )


# ----------------------------------------------------------------------------
# 可调用的叶子
# ----------------------------------------------------------------------------


class Temporal:
    """可调用的时空单元。任何格子都能被 ``cell()`` 调用。"""

    def __init__(self, coord: Coord, payload: Any = None):
        self.coord = coord
        self.payload = payload
        self._handlers: list[Callable] = []
        self.calls = 0

    def on(self, fn: Callable) -> Callable:
        """注册 handler；格子被调用时依次执行。

        handler 可以返回一个字典，其中的键值会合并进调用结果。
        """
        self._handlers.append(fn)
        return fn

    def __call__(self, *args: Any, **kwargs: Any) -> dict:
        """调用当前格子，返回坐标、载荷、调用次数和 handler 扩展结果。"""
        self.calls += 1
        result = {
            "coord": self.coord.as_dict(),
            "payload": self.payload,
            "calls": self.calls,
        }

        for handler in self._handlers:
            update = handler(self, *args, **kwargs)
            if update is None:
                continue
            if not isinstance(update, dict):
                raise TypeError(
                    f"格子 {self.coord} 的 handler 必须返回 dict 或 None，"
                    f"实际返回 {type(update).__name__}"
                )
            result.update(update)

        return result

    def __repr__(self) -> str:
        return f"Temporal({self.coord})"


# ----------------------------------------------------------------------------
# 四维网格的逐层索引视图
# ----------------------------------------------------------------------------


class _AxisView:
    """支持 ``grid[a][b][c][d]`` 的逐层索引视图。"""

    def __init__(
        self,
        grid: list,
        axes: tuple[Axis, ...],
        depth: int = 0,
    ):
        self._grid = grid
        self._axes = axes
        self._depth = depth

    def __getitem__(self, key: Any):
        axis = self._axes[self._depth]
        index = axis.resolve(key)
        child = self._grid[index]

        if self._depth == len(self._axes) - 1:
            return child
        return _AxisView(child, self._axes, self._depth + 1)


# ----------------------------------------------------------------------------
# 四维时空容器
# ----------------------------------------------------------------------------


class Phoon:
    """四维时空网格：时代 × 时刻 × 类别 × 实体。

    所有格子在构造时即存在。时间标签只是坐标，不限制访问顺序；
    过去、现在、未来可以在同一次 ``call_all`` 中被同时调用。
    """

    def __init__(
        self,
        *,
        eras: Optional[Iterable] = None,
        moments: Optional[Iterable] = None,
        categories: Optional[Iterable] = None,
        entities: Optional[Iterable] = None,
        now: Optional[datetime] = None,
        when: Optional[Callable[..., datetime]] = None,
        payload: Any = None,
        payload_fn: Optional[Callable[[Coord], Any]] = None,
    ):
        self.axes: tuple[Axis, ...] = (
            Axis("era", eras if eras is not None else DEFAULT_ERAS),
            Axis("moment", moments if moments is not None else DEFAULT_MOMENTS),
            Axis("category", categories if categories is not None else DEFAULT_CATEGORIES),
            Axis("entity", entities if entities is not None else DEFAULT_ENTITIES),
        )
        self._now = now or datetime.now()
        self._when_fn = when or self._default_when
        self._payload_fn = payload_fn
        self._default_payload = payload
        self._grid = self._build_grid()

    def _default_when(
        self,
        era: Any,
        moment: Any,
        category: Any,
        entity: Any,
        now: datetime,
    ) -> datetime:
        era_name = _value(era)
        moment_index = self.axes[1].resolve(moment)

        if era_name in DEFAULT_DAY_OFFSETS:
            offsets = DEFAULT_DAY_OFFSETS[era_name]
            if moment_index < len(offsets):
                days = offsets[moment_index]
            else:
                days = moment_index * 15
        else:
            era_index = self.axes[0].resolve(era)
            # 自定义轴的兜底规则：每个时代跨度 30 天，每个时刻跨度 15 天。
            days = (era_index - 1) * 30 + (moment_index - 1) * 15

        return now + timedelta(days=days)

    def _build_grid(self) -> list:
        grid: list = []

        for era in self.axes[0]:
            era_layer = []
            for moment in self.axes[1]:
                moment_layer = []
                for category in self.axes[2]:
                    category_layer = []
                    for entity in self.axes[3]:
                        when = self._when_fn(
                            era, moment, category, entity, self._now
                        )
                        coord = Coord(
                            era=str(_value(era)),
                            moment=str(_value(moment)),
                            category=str(_value(category)),
                            entity=str(_value(entity)),
                            when=when,
                        )

                        if self._payload_fn is not None:
                            cell_payload = self._payload_fn(coord)
                        else:
                            cell_payload = self._default_payload

                        category_layer.append(Temporal(coord, cell_payload))
                    moment_layer.append(category_layer)
                era_layer.append(moment_layer)
            grid.append(era_layer)

        return grid

    # ------------------------------ 索引访问 ------------------------------

    @property
    def root(self) -> _AxisView:
        return _AxisView(self._grid, self.axes, 0)

    def __getitem__(self, key: Any):
        """支持逐层索引和四元组索引。

        Examples:
            p["past"]["late"]["event"]["B"]
            p[("past", "late", "event", "B")]
            p[0][-1][0][1]
        """
        if isinstance(key, tuple):
            view = self.root
            for part in key:
                view = view[part]
            return view
        return self.root[key]

    def at(
        self,
        era: Any,
        moment: Any,
        category: Any,
        entity: Any,
    ) -> Temporal:
        """按四个维度的名字或下标取得叶子格子。"""
        return self[era][moment][category][entity]

    def register(
        self,
        era: Any = None,
        moment: Any = None,
        category: Any = None,
        entity: Any = None,
        handler: Optional[Callable] = None,
    ) -> Callable:
        """给指定坐标注册 handler。

        可直接传入函数，也可作为装饰器使用：

        ```python
        @phoon.register("past", "late", "event", "B")
        def handler(cell):
            ...
        ```
        """
        if era is None or moment is None or category is None or entity is None:
            raise TypeError(
                "register() 需要 era、moment、category、entity 四个坐标参数"
            )

        def decorate(fn: Callable) -> Callable:
            self.at(era, moment, category, entity).on(fn)
            return fn

        if handler is not None:
            return decorate(handler)
        return decorate

    # ------------------------------ 遍历 ------------------------------

    def cells(self) -> Iterator[Temporal]:
        """按轴顺序遍历全部叶子。"""

        def walk(layer: list, depth: int) -> Iterator[Temporal]:
            if depth == len(self.axes) - 1:
                yield from layer
                return

            for child in layer:
                yield from walk(child, depth + 1)

        yield from walk(self._grid, 0)

    def coords(self) -> Iterator[Coord]:
        """遍历全部坐标。"""
        return (cell.coord for cell in self.cells())

    def __len__(self) -> int:
        result = 1
        for axis in self.axes:
            result *= len(axis)
        return result

    # ------------------------------ 同时调用 ------------------------------

    def call_all(self, *args: Any, **kwargs: Any) -> list[dict]:
        """一次性同步调用全部格子。

        时间顺序不影响调用：过去、现在、未来的所有坐标都可在同一轮中被读取。
        """
        return [cell(*args, **kwargs) for cell in self.cells()]

    # 语义别名。
    happen = call_all
    simultaneously = call_all

    async def call_all_async(self, *args: Any, **kwargs: Any) -> list[dict]:
        """并发调用全部格子。

        每个协程先让出一次事件循环，使所有格子在同一轮调度中推进；
        若 handler 内部包含真实异步 IO，可在 handler 中自行 await。
        """

        async def invoke(cell: Temporal) -> dict:
            await asyncio.sleep(0)
            return cell(*args, **kwargs)

        return await asyncio.gather(*(invoke(cell) for cell in self.cells()))

    happen_async = call_all_async
    simultaneously_async = call_all_async

    def timeline(self, *args: Any, **kwargs: Any) -> list[dict]:
        """调用全部格子，并按坐标中的 ``when`` 排序。"""
        results = self.call_all(*args, **kwargs)
        return sorted(results, key=lambda item: item["coord"]["when"])

    def snapshot(self) -> list[dict]:
        """不增加调用次数的静态快照。"""
        return [
            {
                "coord": cell.coord.as_dict(),
                "payload": cell.payload,
                "calls": cell.calls,
            }
            for cell in self.cells()
        ]

    def __repr__(self) -> str:
        shape = " × ".join(str(len(axis)) for axis in self.axes)
        return (
            f"Phoon(shape=({shape}), cells={len(self)}, "
            f"now={self._now.isoformat(timespec='seconds')})"
        )


# 兼容早期命名。
PhOOn = Phoon
