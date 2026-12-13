"""phoon 示例：过去、现在、未来同时可调用。"""

from __future__ import annotations

import asyncio

from phoon import Phoon


async def main() -> None:
    phoon = Phoon()
    print(phoon)

    print("\n== 单点调用：past.late.event.B ==")
    print(phoon.at("past", "late", "event", "B")())

    print("\n== 过去、现在、未来同时调用 ==")
    results = await phoon.call_all_async()
    for item in results:
        coord = item["coord"]
        print(
            f"{coord['when']}  "
            f"{coord['era']:<7} {coord['moment']:<5} "
            f"{coord['category']:<5} {coord['entity']} "
            f"payload={item['payload']!r}"
        )

    print("\n== 按时间排序的时间线（前 5 条） ==")
    for item in phoon.timeline()[:5]:
        coord = item["coord"]
        print(f"{coord['when']}  {coord['era']:<7} {coord['entity']}")


if __name__ == "__main__":
    asyncio.run(main())
