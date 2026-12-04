from uuid import UUID

from fastapi import APIRouter
from fastapi.params import Depends


from backend.api.dependencies import get_current_user, get_session, get_friends_service
from backend.docs.friends import FriendsDocumentation
from backend.schemas.friends import FriendshipResponseSchema, RequestResponseSchema
from backend.services.friends import FriendsService

router = APIRouter(tags=["Friends"], prefix="/friends")


@router.get(
    "",
    response_model=list[FriendshipResponseSchema],
    **FriendsDocumentation.get_friends
)
async def get_friends(
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    result = await service.get_user_friends(current_user)
    return result


@router.get(
    "/requests",
    response_model=list[RequestResponseSchema],
    **FriendsDocumentation.get_requests
)
async def get_requests(
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    result = await service.get_user_requests(current_user)
    return result


@router.post(
    "/requests/{friend_id}",
    **FriendsDocumentation.request_friend
)
async def request_friend(
    friend_id: UUID,
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    await service.add_request(current_user, friend_id)
    return {"Success": True}


@router.patch(
    "/accept/{friend_id}",
    **FriendsDocumentation.accept_request
)
async def accept_request(
    friend_id: UUID,
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    await service.accept_request(current_user, friend_id)
    return {"Success": True}


@router.delete(
    "/delete/{friend_id}",
    **FriendsDocumentation.remove_friend
)
async def remove_friend(
    friend_id: UUID,
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    await service.remove_friend(current_user, friend_id)
    return {"Success": True}


@router.delete(
    "/decline/{friend_id}",
    **FriendsDocumentation.decline_request
)
async def decline_request(
    friend_id: UUID,
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    await service.decline_request(current_user, friend_id)
    return {"Success": True}


@router.patch(
    "/block/{friend_id}",
    **FriendsDocumentation.block_user
)
async def block_user(
    friend_id: UUID,
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    await service.block_user(current_user, friend_id)
    return {"Success": True}


@router.delete(
    "/unblock/{friend_id}",
    **FriendsDocumentation.unblock_user
)
async def unblock_user(
    friend_id: UUID,
    current_user: UUID = Depends(get_current_user),
    service: FriendsService = Depends(get_friends_service),
):
    await service.unblock_user(current_user, friend_id)
    return {"Success": True}
