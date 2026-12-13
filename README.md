# phoon

把「过去 / 现在 / 未来 × 时刻 × 类别 × 实体」做成一个四维网格。每个叶子都是可调用对象：

```python
result = p["past"]["late"]["event"]["B"]()
```

时间在 `phoon` 中是坐标，而不是必须依次等待的执行顺序。所有格子在 `Phoon()` 构造时即已存在，`call_all()` / `call_all_async()` 可以一次性触发全部坐标。

## 安装

```bash
pip install -e .
```

开发依赖：

```bash
pip install -e ".[dev]"
```

## 快速开始

```python
from phoon import Phoon

p = Phoon()

# 语义访问
print(p.at("past", "late", "event", "B")())

# 逐层索引
print(p["future"]["early"]["data"]["A"]())

# 四元组索引
print(p[("present", "mid", "event", "A")]())

# 数字下标，支持负数
print(p[0][-1][0][1]())

# 一次性调用全部 36 个格子
results = p.call_all()

# 并发调用
import asyncio
results = asyncio.run(p.call_all_async())

# 按坐标时间排序
timeline = p.timeline()

# 不增加调用次数的静态快照
snapshot = p.snapshot()
```

## 注册 handler

```python
@p.register("future", "early", "event", "A")
def add_forecast(cell, *args, **kwargs):
    return {"forecast": "ready"}

result = p.at("future", "early", "event", "A")()
```

handler 返回的字典会合并进调用结果；返回 `None` 表示不修改结果。

## 自定义轴和时间

```python
from datetime import datetime

p = Phoon(
    eras=["yesterday", "today", "tomorrow"],
    moments=["am", "pm"],
    categories=["metric"],
    entities=["x"],
    now=datetime(2026, 1, 1),
    when=lambda era, moment, category, entity, now: now,
    payload_fn=lambda coord: {"era": coord.era},
)
```

## 运行示例和测试

```bash
python -m phoon
python examples/demo.py
pytest
```

## 发布到 PyPI

先确认包名 `phoon` 未被占用。若已被占用，可改用 `phoon-timegrid` 等名称，并同步修改 `pyproject.toml`。

```bash
python -m build
python -m twine upload dist/*
```

上传时使用 PyPI API Token。不要把 token 写进仓库或命令历史；推荐使用：

```bash
export TWINE_USERNAME="__token__"
export TWINE_PASSWORD="pypi-..."
python -m twine upload dist/*
```

## 推送到 GitHub

```bash
git init
git add .
git commit -m "Initial commit: phoon four-dimensional temporal grid"
git branch -M main
git remote add origin https://github.com/Cmdts/phoon.git
git push -u origin main
```

## 许可证

MIT
