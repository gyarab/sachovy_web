from uuid import UUID

from fastapi import APIRouter
from fastapi.params import Depends


from backend.api.dependencies import get_current_user, get_session, get_friends_service
from backend.schemas.friends import FriendshipResponseSchema, RequestResponseSchema
from backend.services.friends import FriendsService

router = APIRouter(tags=["Friends"], prefix="/friends")

@router.get("", response_model=list[FriendshipResponseSchema])
async def get_friends(current_user: UUID = Depends(get_current_user), service: FriendsService = Depends(get_friends_service)):
    result = await service.get_user_friends(current_user)
    return result

@router.get("/requests", response_model=list[RequestResponseSchema])
async def get_requests(current_user: UUID = Depends(get_current_user), service: FriendsService = Depends(get_friends_service)):
    result = await service.get_user_requests(current_user)
    return result

@router.post("/requests/{friend_id}")
async def request_friend(friend_id: UUID, current_user: UUID = Depends(get_current_user),
                         service: FriendsService = Depends(get_friends_service)):
    await service.add_request(current_user, friend_id)
    return {"Success": True}

@router.patch("/accept/{friend_id}")
async def accept_request(friend_id: UUID, current_user: UUID = Depends(get_current_user),
                         service: FriendsService = Depends(get_friends_service)):
    await service.accept_request(current_user, friend_id)
    return {"Success": True}

@router.delete("/{friend_id}")
async def remove_friend(friend_id: UUID, current_user: UUID = Depends(get_current_user),
                        service: FriendsService = Depends(get_friends_service)):
    await service.remove_friend(current_user, friend_id)
    return {"Success": True}


@router.delete("/decline/{friend_id}")
async def decline_request(friend_id: UUID, current_user: UUID = Depends(get_current_user),
                          service: FriendsService = Depends(get_friends_service)):
    await service.decline_request(current_user, friend_id)
    return {"Success": True}

@router.patch("/block/{friend_id}")
async def block_user(friend_id: UUID, current_user: UUID = Depends(get_current_user), service: FriendsService = Depends(get_friends_service)):
    await service.block_user(current_user, friend_id)
    return {"Success": True}

@router.delete("/unblock/{friend_id}")
async def unblock_user(friend_id: UUID, current_user: UUID = Depends(get_current_user), service: FriendsService = Depends(get_friends_service)):
    await service.unblock_user(current_user, friend_id)
    return {"Success": True}