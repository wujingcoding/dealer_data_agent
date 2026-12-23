"""第五课，观察多轮条件。依赖离线规划器与上下文函数，独立运行。"""
import asyncio
from app.agent.context import merge_context
from app.agent.demo_planner import demo_planner


async def main():
    """把每轮增量与合并后的状态并排打印。"""
    previous = None
    for message in ["德国比亚迪多少家？", "只看柏林呢？", "那法国呢？"]:
        decision = await demo_planner(message, previous)
        previous = merge_context(decision, previous)
        print(message, decision.changes.model_dump(exclude_unset=True), "→", previous)


if __name__ == "__main__":
    asyncio.run(main())
