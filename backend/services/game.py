import json
import random
import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException

from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_409_CONFLICT, HTTP_404_NOT_FOUND, HTTP_403_FORBIDDEN, HTTP_405_METHOD_NOT_ALLOWED, \
    HTTP_400_BAD_REQUEST

from backend.core.utils import swap_score
from backend.db.models import Game
from backend.db.repositories.friends import FriendsRepository
from backend.db.repositories.game import GameRepository
from backend.db.repositories.user import UserRepository
from backend.db.storage import storage
from backend.schemas.game import GameCreateSchema
from backend.services.user import UserService


class GameService:
    def __init__(self, session: AsyncSession):
        self.repo = GameRepository(session)
        self.user_service = UserService(session)
        self.friend_repo = FriendsRepository(session)

    async def get_user_games(self, user_id: uuid.UUID, limit: int = 20, offset: int = 0):
        games, total = await self.repo.get_games_by_user(user_id=user_id, limit=limit, offset=offset)
        return {
            "items": games,
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    async def create_game(self, player_1: uuid.UUID, payload: GameCreateSchema):
        if payload.opponent_id is not None and payload.opponent_id == player_1:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail="You cannot challenge yourself",
            )

        player = await self.user_service.get_user_by_id(player_1)

        color = random.choice(["white", "black"]) if payload.color == "random" else payload.color
        base_seconds = int(payload.time_control.split("+")[0])
        initial_time_ms = base_seconds * 1000

        game = Game(
            is_rated=payload.is_rated,
            is_privated=payload.opponent_id is not None,
            time_control=payload.time_control,
            white_time_left_ms=initial_time_ms,
            black_time_left_ms=initial_time_ms,
            status="waiting",
        )

        if color == "white":
            game.white_player_id = player.id
            game.white_elo = player.elo
        else:
            game.black_player_id = player.id
            game.black_elo = player.elo

        game = await self.repo.create_game(game=game)
        await self.repo.commit()

        if payload.opponent_id is not None:
            check = await self.friend_repo.check_exist_request(
                player_1, payload.opponent_id
            )
            if check is None or check.status != "accepted":
                raise HTTPException(
                    status_code=HTTP_403_FORBIDDEN,
                    detail="Opponent must be in your friends list",
                )

            opponent = await self.user_service.get_user_by_id(payload.opponent_id)
            invite_id = str(uuid.uuid4())

            invite_data = {
                "invite_id": invite_id,
                "game_id": str(game.id),
                "inviter_id": str(player.id),
                "inviter_name": player.name,
                "inviter_elo": player.elo,
                "opponent_id": str(opponent.id),
                "time_control": payload.time_control,
                "is_rated": payload.is_rated,
            }

            await storage.set(
                f"invite_id:{invite_id}",
                json.dumps(invite_data),
                ex=60,
            )
            print(invite_data)
            # tady by mel byt websocket
            # await notification_manager.send_to_user(opponent.id, {"type": "game_invite", "payload": invite_data})

        return game

    async def remove_game(self, current_user: uuid.UUID, game: Game):
        if str(current_user) != str(game.white_player_id) and str(current_user) != str(game.black_player_id):
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You are not a player in this game")
        if game.status != "waiting":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is already started or finished")
        await self.repo.delete_game(game)
        await self.repo.commit()

    async def accept_invite(self, current_user, invite_id: uuid.UUID):
        invite_data = await storage.get(f"invite_id:{invite_id}")
        if invite_data is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Invite not found")
        invite_data = json.loads(invite_data)
        if str(invite_data["opponent_id"]) != str(current_user):
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="This invite is not for you")
        game = await self.repo.get_game_by_id(invite_data["game_id"])
        if game is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Game not found")
        if game.status != "waiting":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is already started or finished")
        result = await self.repo.join_game(game=game, white_player_id=current_user) if game.white_player_id is None else await self.repo.join_game(game=game, black_player_id=current_user)
        await self.repo.commit()
        await self.repo.refresh(game)
        await storage.delete(f"invite_id:{invite_id}")
        return result

    async def decline_invite(self, current_user, invite_id: uuid.UUID):
        invite_data = await storage.get(f"invite_id:{invite_id}")
        if invite_data is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Invite not found")
        invite_data = json.loads(invite_data)
        if str(invite_data["opponent_id"]) != str(current_user):
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="This invite is not for you")
        game = await self.repo.get_game_by_id(invite_data["game_id"])
        if game.status != "waiting":
            raise HTTPException(status_code=HTTP_405_METHOD_NOT_ALLOWED, detail="Game is already started or finished")
        if game is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Game not found")
        await self.repo.delete_game(game)
        await self.repo.commit()
        await storage.delete(f"invite_id:{invite_id}")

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


    async def rematch_invite(self, game: Game, user_id: uuid.UUID):
        if game.status != "finished":
            raise HTTPException(
                status_code=HTTP_405_METHOD_NOT_ALLOWED,
                detail="Game is not finished",
            )

        if str(user_id) not in (str(game.white_player_id), str(game.black_player_id)):
            raise HTTPException(
                status_code=HTTP_403_FORBIDDEN,
                detail="You are not a player in this game",
            )

        if game.finished_at is None or datetime.utcnow() - game.finished_at > timedelta(seconds=60):
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail="Rematch window (60s) has expired",
            )

        if await storage.get(f"rematch_closed:{game.id}") is not None:
            raise HTTPException(
                status_code=HTTP_400_BAD_REQUEST,
                detail="Rematch is no longer available for this game",
            )

        redis_key = f"rematch_invite:{game.id}"
        if await storage.get(redis_key) is not None:
            raise HTTPException(
                status_code=HTTP_409_CONFLICT,
                detail="Rematch offer is already pending",
            )

        opponent_id = (
            game.black_player_id
            if user_id == game.white_player_id
            else game.white_player_id
        )

        data = {
            "old_game_id": str(game.id),
            "requester_id": str(user_id),
            "opponent_id": str(opponent_id),
        }

        seconds_passed = int((datetime.utcnow() - game.finished_at).total_seconds())
        ttl = max(10, 60 - seconds_passed)

        await storage.set(redis_key, json.dumps(data), ex=ttl)

        # await notification_manager.send_to_user(opponent_id, {"type": "rematch_offered", "payload": data})

    async def rematch_accept(self, game: Game, user_id: uuid.UUID):
        if str(user_id) not in (str(game.white_player_id), str(game.black_player_id)):
            raise HTTPException(
                status_code=HTTP_403_FORBIDDEN,
                detail="You are not a player in this game",
            )

        if game.status != "finished":
            raise HTTPException(
                status_code=HTTP_405_METHOD_NOT_ALLOWED,
                detail="Game is not finished",
            )
        invite = await storage.get(f"rematch_invite:{game.id}")

        if invite is None:
            raise HTTPException(
                status_code=HTTP_404_NOT_FOUND,
                detail="Rematch invite not found",
            )

        invite = json.loads(invite)

        if invite["requester_id"] == str(user_id):
            raise HTTPException(
                status_code=HTTP_403_FORBIDDEN,
                detail="You cannot accept your own rematch invite",
            )

        swapped_score = swap_score(game.score)
        base_seconds = int(game.time_control.split("+")[0])
        initial_time_ms = base_seconds * 1000
        new_game = Game(white_player_id=game.black_player_id,
                        black_player_id=game.white_player_id,
                        status="playing",
                        score=swapped_score,
                        is_rated=game.is_rated,
                        white_elo=game.black_player.elo,
                        black_elo=game.white_player.elo,
                        time_control=game.time_control,
                        white_time_left_ms=initial_time_ms,
                        black_time_left_ms=initial_time_ms,
                        started_at=datetime.utcnow(),
                        is_privated=True
                        )
        await self.repo.create_game(new_game)
        await self.repo.commit()

        # await notification_manager.send_to_user(
        #     uuid.UUID(invite["requester_id"]),
        #     {"type": "rematch_accepted", "new_game_id": str(new_game.id)},
        # )

        await storage.delete(f"rematch_invite:{game.id}")
        await storage.set(f"rematch_closed:{game.id}", "1", ex=60)
        return await self.repo.get_game_by_id(new_game.id)

    async def rematch_decline(self, game: Game, user_id: uuid.UUID):
        if str(user_id) not in (str(game.white_player_id), str(game.black_player_id)):
            raise HTTPException(
                status_code=HTTP_403_FORBIDDEN,
                detail="You are not a player in this game",
            )

        if game.status != "finished":
            raise HTTPException(
                status_code=HTTP_405_METHOD_NOT_ALLOWED,
                detail="Game is not finished",
            )
        invite = await storage.get(f"rematch_invite:{game.id}")
        if invite is None:
            raise HTTPException(
                status_code=HTTP_404_NOT_FOUND,
                detail="Rematch invite not found",
            )
        invite = json.loads(invite)

        if invite["requester_id"] == str(user_id):
            raise HTTPException(
                status_code=HTTP_403_FORBIDDEN,
                detail="You cannot decline your own rematch invite",
            )

        await storage.delete(f"rematch_invite:{game.id}")
        await storage.set(f"rematch_closed:{game.id}", "1", ex=60)

        # await notification_manager.send_to_user(
        #     uuid.UUID(invite["requester_id"]),
        #     {"type": "rematch_declined", "game_id": str(game.id)},
        # )