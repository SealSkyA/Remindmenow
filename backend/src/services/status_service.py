from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..models.status import StatusTemplate

PRESET_STATUSES = [
    {"name": "待办", "color": "#8c8c8c", "sort_order": 0},
    {"name": "进行中", "color": "#1677ff", "sort_order": 1},
    {"name": "已完成", "color": "#52c41a", "sort_order": 2},
    {"name": "已逾期", "color": "#ff4d4f", "sort_order": 3},
    {"name": "已取消", "color": "#d9d9d9", "sort_order": 4},
]

async def create_preset_statuses(db: AsyncSession, user_id: int):
    for s in PRESET_STATUSES:
        db.add(StatusTemplate(user_id=user_id, name=s["name"], color=s["color"], is_preset=True, sort_order=s["sort_order"]))
    await db.flush()

async def ensure_preset_statuses(db: AsyncSession, user_id: int):
    result = await db.execute(
        select(StatusTemplate).where(StatusTemplate.user_id == user_id, StatusTemplate.is_preset == True)
    )
    if not result.scalars().all():
        await create_preset_statuses(db, user_id)
        await db.flush()
