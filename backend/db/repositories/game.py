import uuid

from sqlalchemy import select, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from backend.db.models import Game, User


class GameRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_game(self, game: Game):
        self.session.add(game)
        await self.session.flush()
        return game

    async def get_games_by_user(self, user_id: uuid.UUID):
        stmt = (
            select(Game)
            .options(
                joinedload(Game.player_1),
                joinedload(Game.player_2),
                joinedload(Game.winner),
            )
            .where(
                or_(
                    Game.player_1_id == user_id,
                    Game.player_2_id == user_id,
                ),
            )
            .order_by(desc(Game.created_at))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_open_games(self) -> list[Game]:
        stmt = (
            select(Game)
            .options(
                joinedload(Game.white_player),
                joinedload(Game.black_player),
            )
            .where(Game.status == "waiting")
            .order_by(desc(Game.created_at))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_game_by_id(self, game_id: uuid.UUID) -> Game | None:
        stmt = (
            select(Game)
            .options(
                joinedload(Game.white_player),
                joinedload(Game.black_player),
                joinedload(Game.winner),
            )
            .where(Game.id == game_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def join_game(self, game: Game, black_player_id: uuid.UUID | None = None, white_player_id: uuid.UUID | None = None):
        if black_player_id is not None:
            game.black_player_id = black_player_id
        else:
            game.white_player_id = white_player_id
        game.status = "playing"
        await self.session.flush()
        return game

    async def send_draw_offer(self, game: Game, player_id: uuid.UUID):
        game.draw_offered_by = player_id
        await self.session.flush()
        return game

    async def draw_game(self, game: Game):
        game.status = "finished"
        game.termination = "draw"
        await self.session.flush()
        return game

    async def draw_remove(self, game: Game):
        game.draw_offered_by = None
        await self.session.flush()
        return game

    async def commit(self):
        await self.session.commit()