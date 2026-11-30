import random
import uuid
from fastapi import HTTPException

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_409_CONFLICT, HTTP_404_NOT_FOUND, HTTP_403_FORBIDDEN, HTTP_405_METHOD_NOT_ALLOWED

from backend.db.models import Game
from backend.db.repositories.game import GameRepository
from backend.db.repositories.user import UserRepository
from backend.schemas.game import GameCreateSchema
from backend.services.user import UserService


class GameService:
    def __init__(self, session: AsyncSession):
        self.repo = GameRepository(session)
        self.user_service = UserService(session)

    async def get_user_games(self, user_id: uuid.UUID, limit: int = 20, offset: int = 0):
        games, total = await self.repo.get_games_by_user(user_id=user_id, limit=limit, offset=offset)
        return {
            "items": games,
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    async def create_game(self, player_1: uuid.UUID, payload: GameCreateSchema):
        color = payload.color
        player = await self.user_service.get_user_by_id(player_1)
        game = Game(is_rated=payload.is_rated, time_control=payload.time_control)
        if payload.color == "random":
            color = random.choice(["white", "black"])
        if color == "white":
            game.white_player_id = player.id
            game.white_elo = player.elo
            game.black_player_id = None
        elif color == "black":
            game.white_player_id = None
            game.black_player_id = player.id
            game.black_elo = player.elo
        game.status = "waiting"
        game = await self.repo.create_game(game=game)
        await self.repo.commit()
        return game

    async def get_open_games(self, limit: int = 20, offset: int = 0) -> dict:
        games, total = await self.repo.get_open_games(limit=limit, offset=offset)
        return {
            "items": games,
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    async def join_game(self, game_id: uuid.UUID, player_2):
        game = await self.repo.get_game_by_id(game_id)
        if game is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Game not found")

        if str(game.white_player_id) == player_2 or str(game.black_player_id) == player_2:
            raise HTTPException(status_code=HTTP_409_CONFLICT, detail="You're already in this game")

        if game.status != "waiting":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is already started or finished")

        if game.white_player_id is None:
            await self.repo.join_game(game=game, white_player_id=player_2)
        else:
            await self.repo.join_game(game=game, black_player_id=player_2)
        await self.repo.commit()
        return game

    async def get_game_by_id(self, game_id: uuid.UUID):
        game = await self.repo.get_game_by_id(game_id)
        if game is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Game not found")
        return game

    async def draw_game(self, game: Game, player_id: uuid.UUID):
        if game is None:
            raise HTTPException(status_code=404, detail="Game not found")

        if game.status != "playing":
            raise HTTPException(
                status_code=HTTP_405_METHOD_NOT_ALLOWED,
                detail="Game is not started or already finished"
            )

        player_str = str(player_id)
        if player_str not in (str(game.white_player_id), str(game.black_player_id)):
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You are not a player in this game")

        if game.draw_offered_by is None:
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="No draw offer was sent")

        if str(game.draw_offered_by) == player_str:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't accept your own draw offer")

        white = game.white_player
        black = game.black_player

        if white is None or black is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Player not found")

        await self.user_service.change_user_stat(user=white, result="draw", elo_diff=0)
        await self.user_service.change_user_stat(user=black, result="draw", elo_diff=0)
        result = await self.repo.draw_game(game)
        await self.repo.commit()
        return result

    async def draw_offer(self, game: Game, player_id):
        if game.status != "playing":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is not started or already finished")

        if game.draw_offered_by is not None:
            if str(game.draw_offered_by) == player_id:
                raise HTTPException(status_code=HTTP_409_CONFLICT, detail="You already sent draw offer")
            await self.draw_game(game, player_id)

        result = await self.repo.send_draw_offer(game, player_id)
        await self.repo.commit()
        return result

    async def draw_cancel(self, game: Game, player_id):
        if game.status != "playing":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is not started or already finished")
        if game.draw_offered_by is None:
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="No draw offer was sent")
        if str(game.draw_offered_by) != player_id:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't cancel draw offer")
        await self.repo.draw_remove(game)
        await self.repo.commit()

    async def draw_decline(self, game: Game, player_id):
        if game.status != "playing":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is not started or already finished")
        if game.draw_offered_by is None:
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="No draw offer was sent")
        if str(game.draw_offered_by) == player_id:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't decline your own draw offer")
        await self.repo.draw_remove(game)
        await self.repo.commit()

    async def resign_game(self, game: Game, player_id):
        white = game.white_player
        black = game.black_player

        if white is None or black is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Player not found")

        if str(white.id) != player_id and str(black.id) != player_id:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You are not a player in this game")

        if game.status != "playing":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is not started or already finished")

        if str(white.id) == player_id:
            await self.repo.resign_game(game=game, loser=white, winner=black)
            await self.user_service.change_user_stat(user=white, result="lose", elo_diff=0)
            await self.user_service.change_user_stat(user=black, result="win", elo_diff=0)

        else:
            await self.repo.resign_game(game=game, loser=black, winner=white)
            await self.user_service.change_user_stat(user=white, result="win", elo_diff=0)
            await self.user_service.change_user_stat(user=black, result="lose", elo_diff=0)

        await self.repo.commit()


