from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from pymongo.errors import DuplicateKeyError

from app.auth import require_portal_token
from app.database import get_database
from app.models import User, UserCreate, UserRole, UserUpdate


router = APIRouter(
    prefix="/api/users",
    tags=["Usuarios"],
    dependencies=[Depends(require_portal_token)],
)


def serialize_user(document: dict) -> User:
    return User(
        id=str(document["_id"]),
        name=document["name"],
        email=document["email"],
        role=document.get("role", UserRole.customer),
        created_at=document["created_at"],
    )


def user_document(user: UserCreate) -> dict:
    document = user.model_dump(mode="json")
    document["created_at"] = datetime.now(timezone.utc)
    return document


async def ensure_email_available(
    email: str,
    exclude_id: ObjectId | None = None,
) -> None:
    query: dict = {"email": email}
    if exclude_id is not None:
        query["_id"] = {"$ne": exclude_id}
    existing = await get_database()["users"].find_one(query, {"_id": 1})
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo electrónico.",
        )


async def get_user_document(user_id: str) -> dict:
    document = await get_database()["users"].find_one(
        {"_id": ObjectId(user_id)}
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )
    return document


@router.post("", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate) -> User:
    await ensure_email_available(user.email)
    document = user_document(user)
    try:
        result = await get_database()["users"].insert_one(document)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo electrónico.",
        ) from exc
    document["_id"] = result.inserted_id
    return serialize_user(document)


@router.get("", response_model=list[User])
async def list_users() -> list[User]:
    documents = await (
        get_database()["users"]
        .find()
        .sort("created_at", -1)
        .to_list(length=500)
    )
    return [serialize_user(document) for document in documents]


@router.get("/{user_id}", response_model=User)
async def get_user(
    user_id: str = Path(pattern=r"^[0-9a-fA-F]{24}$"),
) -> User:
    return serialize_user(await get_user_document(user_id))


@router.put("/{user_id}", response_model=User)
async def update_user(
    user: UserUpdate,
    user_id: str = Path(pattern=r"^[0-9a-fA-F]{24}$"),
) -> User:
    object_id = ObjectId(user_id)
    await get_user_document(user_id)
    updates = user.model_dump(mode="json", exclude_none=True)
    if "email" in updates:
        await ensure_email_available(updates["email"], exclude_id=object_id)

    users = get_database()["users"]
    try:
        await users.update_one({"_id": object_id}, {"$set": updates})
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo electrónico.",
        ) from exc
    return serialize_user(await get_user_document(user_id))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str = Path(pattern=r"^[0-9a-fA-F]{24}$"),
) -> Response:
    result = await get_database()["users"].delete_one(
        {"_id": ObjectId(user_id)}
    )
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
