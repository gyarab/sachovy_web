import asyncio
from datetime import datetime, timedelta
from sqlalchemy import delete, text, func
from backend.db.models import Game
from backend.db import session as sess


async def cleanup_stale_games():
    while True:
        try:
            await asyncio.sleep(300)
            if sess.SessionFactory is None:
                continue

            async with sess.SessionFactory() as session:
                stmt = delete(Game).where(
                    Game.status == "waiting",
                    Game.created_at < func.now() - text("interval '300 seconds'"),
                )
                await session.execute(stmt)
                await session.commit()

        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"Error cleaning up stale games: {e}", flush=True)

def swap_score(score: str | None):
    if not score or "-" not in score:
        return "0-0"
    white_pts, black_pts = score.split("-")
    return f"{black_pts}-{white_pts}"

def update_score(current_score: str, white_won: bool | None) -> str:
    first, second = current_score.split("-")
    w_pts, b_pts = float(first), float(second)

    if white_won is True:
        w_pts += 1.0
    elif white_won is False:
        b_pts += 1.0
    else:
        w_pts += 0.5
        b_pts += 0.5

    return f"{w_pts:g}-{b_pts:g}"
