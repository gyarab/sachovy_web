import asyncio
from datetime import datetime, timedelta
from sqlalchemy import delete
from backend.db.models import Game
from backend.db.session import SessionFactory


async def cleanup_stale_games():
    while True:
        try:
            await asyncio.sleep(300)
            if SessionFactory is None:
                continue

            cutoff = datetime.utcnow() - timedelta(minutes=5)

            async with SessionFactory() as session:
                stmt = delete(Game).where(
                    Game.status == "waiting",
                    Game.created_at < cutoff,
                )
                await session.execute(stmt)
                await session.commit()
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error cleaning up stale games: {e}")

def swap_score(score: str | None):
    if not score or "-" not in score:
        return "0-0"
    white_pts, black_pts = score.split("-")
    return f"{black_pts}-{white_pts}"
