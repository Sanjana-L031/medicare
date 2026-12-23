"""
Language management endpoints
"""
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from app.services.translation_service import translation_service
from app.core.dependencies import get_current_user
from app.core.database import get_database

router = APIRouter()


@router.get("/supported")
async def get_supported_languages():
    """
    Get list of supported languages
    """
    languages = translation_service.get_supported_languages()
    
    return JSONResponse(
        content={
            "languages": [
                {"code": code, "name": name}
                for code, name in languages.items()
            ],
            "count": len(languages)
        }
    )


@router.post("/detect")
async def detect_language(text: str):
    """
    Detect language of given text
    """
    detected = translation_service.detect_language(text)
    language_name = translation_service.get_language_name(detected)
    
    return JSONResponse(
        content={
            "detected_language": detected,
            "language_name": language_name
        }
    )


@router.put("/preference")
async def update_language_preference(
    language_code: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Update user's language preference
    """
    # Validate language code
    if not translation_service.is_supported_language(language_code):
        return JSONResponse(
            content={
                "error": "Unsupported language",
                "supported_languages": list(translation_service.SUPPORTED_LANGUAGES.keys())
            },
            status_code=400
        )
    
    # Update user's preferred language
    db = get_database()
    users_collection = db.users
    
    result = await users_collection.update_one(
        {"email": current_user["email"]},
        {"$set": {"preferred_language": language_code}}
    )
    
    if result.modified_count > 0:
        return JSONResponse(
            content={
                "message": "Language preference updated",
                "language": language_code,
                "language_name": translation_service.get_language_name(language_code)
            }
        )
    
    return JSONResponse(
        content={"message": "Language preference unchanged"},
        status_code=200
    )


@router.get("/preference")
async def get_language_preference(
    current_user: dict = Depends(get_current_user)
):
    """
    Get user's current language preference
    """
    language_code = current_user.get("preferred_language", "en")
    language_name = translation_service.get_language_name(language_code)
    
    return JSONResponse(
        content={
            "language": language_code,
            "language_name": language_name
        }
    )
