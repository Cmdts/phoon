"""``python -m phoon`` 演示入口。"""

from __future__ import annotations

import asyncio

from .core import Phoon


async def main() -> None:
    phoon = Phoon()
    print(phoon)

    print("\n单点调用：past.late.event.B")
    print(phoon.at("past", "late", "event", "B")())

    print("\n同时调用全部格子（async）：")
    results = await phoon.call_all_async()
    print(f"共调用 {len(results)} 个格子")

    for item in results[:5]:
        coord = item["coord"]
        print(
            f"{coord['when']}  "
            f"{coord['era']:<7} {coord['moment']:<5} "
            f"{coord['category']:<5} {coord['entity']} "
            f"payload={item['payload']!r}"
        )


if __name__ == "__main__":
    asyncio.run(main())
