from fastapi import APIRouter
from fastapi.params import Depends

from backend.api.dependencies import get_current_user, get_chat_service, get_user_game
from backend.docs.chat import ChatDocumentation
from backend.schemas.chat import MessageSchema, MessageResponseSchema

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("/{game_id}/message",
             response_model=MessageResponseSchema,
             **ChatDocumentation.send_message)
async def send_message(data: MessageSchema,
                       current_user = Depends(get_current_user),
                       game = Depends(get_user_game),
                       service  = Depends(get_chat_service)):
    message = await service.send_message(data=data, user_id=current_user, game=game)
    return message

@router.get("/{game_id}/messages",
            response_model=list[MessageResponseSchema],
            **ChatDocumentation.get_game_messages)
async def get_game_messages(current_user = Depends(get_current_user),
                            game = Depends(get_user_game),
                            service  = Depends(get_chat_service)):
    messages = await service.get_game_messages(game=game, current_user=current_user)
    return messages