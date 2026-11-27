from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.chat import router as chat_router
from app.api.v1.contracts import router as contracts_router
from app.api.v1.documents import router as documents_router
from app.api.v1.matters import router as matters_router
from app.api.v1.profile import router as profile_router
from app.api.v1.workspace import router as workspace_router

router = APIRouter(prefix="/api/v1")
router.include_router(auth_router)
router.include_router(chat_router)
router.include_router(matters_router)
router.include_router(profile_router)
router.include_router(documents_router)
router.include_router(workspace_router)
router.include_router(contracts_router)
