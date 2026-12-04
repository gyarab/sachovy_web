import uuid
from datetime import datetime

from sqlalchemy import select, or_, desc, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from backend.core.utils import update_score
from backend.db.models import Game, User
from backend.db.repositories.user import UserRepository


class GameRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def create_game(self, game: Game):
        self.session.add(game)
        await self.session.flush()
        return game

    async def delete_game(self, game: Game):
        await self.session.delete(game)
        await self.session.flush()

    async def get_games_by_user(self, user_id: uuid.UUID, limit: int = 10, offset: int = 0):
        count_stmt = select(func.count(Game.id)).where(or_(Game.white_player_id == user_id,
                                                           Game.black_player_id == user_id))
        total = await self.session.scalar(count_stmt) or 0
        stmt = (
            select(Game)
            .options(
                joinedload(Game.white_player),
                joinedload(Game.black_player),
                joinedload(Game.winner),
            )
            .where(
                or_(
                    Game.white_player_id == user_id,
                    Game.black_player_id == user_id,
                ),
            )
            .order_by(desc(Game.created_at)).limit(limit).offset(offset)
        )
        result = await self.session.execute(stmt)
        games = list(result.unique().scalars().all())

        return games, total

    async def get_open_games(self, limit: int = 20, offset: int = 0) -> tuple[list[Game], int]:
        count_stmt = select(func.count(Game.id)).where(and_(Game.status == "waiting", Game.is_privated == False))
        total = await self.session.scalar(count_stmt) or 0

        stmt = (
            select(Game)
            .options(
                joinedload(Game.white_player),
                joinedload(Game.black_player),
            )
            .where(and_(Game.status == "waiting", Game.is_privated == False))
            .order_by(desc(Game.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        games = list(result.unique().scalars().all())

        return games, total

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
            player = await self.user_repo.get_user_by_id(black_player_id)
            game.black_elo = player.elo
        else:
            game.white_player_id = white_player_id
            player = await self.user_repo.get_user_by_id(white_player_id)
            game.white_elo = player.elo
        game.status = "playing"
        game.started_at = func.now()
        await self.session.flush()
        return game

    async def send_draw_offer(self, game: Game, player_id: uuid.UUID):
        game.draw_offered_by = player_id
        await self.session.flush()
        return game

    async def draw_game(self, game: Game):
        game.status = "finished"
        game.termination = "draw"
        game.score = update_score(game.score, None)
        game.finished_at = datetime.utcnow()
        await self.session.flush()
        return game

    async def draw_remove(self, game: Game):
        game.draw_offered_by = None
        await self.session.flush()
        return game

    async def resign_game(self, game: Game, loser: User, winner: User) -> Game:
        game.status = "finished"
        game.termination = "resign"
        game.finished_at = datetime.utcnow()
        game.winner_id = winner.id
        game.score = update_score(game.score, white_won=(winner.id == game.white_player_id))

        await self.session.flush()
        return game

    async def refresh(self, instance):
        await self.session.refresh(instance)

    async def commit(self):
        await self.session.commit()