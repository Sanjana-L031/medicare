"""
Chat endpoints for AI-powered healthcare assistant
"""
from fastapi import APIRouter, HTTPException, status, Depends
from app.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
    ConversationResponse,
    ConversationHistoryResponse,
    MessageResponse
)
from app.services.ai_service import ai_service
from app.core.dependencies import get_current_user_id
from app.core.database import get_conversations_collection, get_messages_collection
from datetime import datetime
from bson import ObjectId
from typing import List

router = APIRouter()


@router.post("/", response_model=ChatMessageResponse)
async def send_message(
    request: ChatMessageRequest,
    user_id: str = Depends(get_current_user_id)
):
    """
    Send a message to the AI healthcare assistant
    
    - **message**: User's message (1-2000 characters)
    - **conversation_id**: Optional conversation ID (creates new if not provided)
    - **language**: Preferred language (default: en)
    """
    conversations_collection = get_conversations_collection()
    messages_collection = get_messages_collection()
    
    try:
        # Get or create conversation
        if request.conversation_id:
            # Verify conversation exists and belongs to user
            conversation = await conversations_collection.find_one({
                "_id": ObjectId(request.conversation_id),
                "user_id": user_id
            })
            
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found"
                )
            
            conversation_id = request.conversation_id
        else:
            # Create new conversation
            new_conversation = {
                "user_id": user_id,
                "title": request.message[:50] + "..." if len(request.message) > 50 else request.message,
                "language": request.language,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "message_count": 0,
                "is_active": True
            }
            
            result = await conversations_collection.insert_one(new_conversation)
            conversation_id = str(result.inserted_id)
        
        # Get conversation history for context
        history_cursor = messages_collection.find({
            "conversation_id": conversation_id
        }).sort("timestamp", 1).limit(20)
        
        history = await history_cursor.to_list(length=20)
        
        # Build conversation history for AI
        conversation_history = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in history
        ]
        
        # Save user message
        user_message = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "role": "user",
            "content": request.message,
            "language": request.language,
            "timestamp": datetime.utcnow(),
            "sources": None,
            "safety_warning": None,
            "is_emergency": False
        }
        
        await messages_collection.insert_one(user_message)
        
        # Generate AI response
        ai_response = await ai_service.generate_response(
            message=request.message,
            conversation_history=conversation_history,
            language=request.language
        )
        
        # Save assistant message
        assistant_message = {
            "conversation_id": conversation_id,
            "user_id": user_id,
            "role": "assistant",
            "content": ai_response["response"],
            "language": request.language,
            "timestamp": datetime.utcnow(),
            "sources": ai_response.get("sources"),
            "safety_warning": ai_response.get("safety_warning"),
            "is_emergency": ai_response.get("is_emergency", False)
        }
        
        result = await messages_collection.insert_one(assistant_message)
        message_id = str(result.inserted_id)
        
        # Update conversation
        await conversations_collection.update_one(
            {"_id": ObjectId(conversation_id)},
            {
                "$set": {"updated_at": datetime.utcnow()},
                "$inc": {"message_count": 2}
            }
        )
        
        return ChatMessageResponse(
            response=ai_response["response"],
            conversation_id=conversation_id,
            message_id=message_id,
            timestamp=assistant_message["timestamp"].isoformat(),
            sources=ai_response.get("sources"),
            safety_warning=ai_response.get("safety_warning"),
            is_emergency=ai_response.get("is_emergency", False)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing message: {str(e)}"
        )


@router.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations(user_id: str = Depends(get_current_user_id)):
    """
    Get all conversations for the current user
    """
    conversations_collection = get_conversations_collection()
    
    try:
        cursor = conversations_collection.find({
            "user_id": user_id,
            "is_active": True
        }).sort("updated_at", -1)
        
        conversations = await cursor.to_list(length=100)
        
        return [
            ConversationResponse(
                id=str(conv["_id"]),
                title=conv.get("title", "New Conversation"),
                language=conv.get("language", "en"),
                message_count=conv.get("message_count", 0),
                created_at=conv["created_at"].isoformat(),
                updated_at=conv["updated_at"].isoformat()
            )
            for conv in conversations
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching conversations: {str(e)}"
        )


@router.get("/conversations/{conversation_id}", response_model=ConversationHistoryResponse)
async def get_conversation_history(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    Get conversation details with all messages
    """
    conversations_collection = get_conversations_collection()
    messages_collection = get_messages_collection()
    
    try:
        # Get conversation
        conversation = await conversations_collection.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id
        })
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Get all messages
        cursor = messages_collection.find({
            "conversation_id": conversation_id
        }).sort("timestamp", 1)
        
        messages = await cursor.to_list(length=1000)
        
        conversation_response = ConversationResponse(
            id=str(conversation["_id"]),
            title=conversation.get("title", "New Conversation"),
            language=conversation.get("language", "en"),
            message_count=conversation.get("message_count", 0),
            created_at=conversation["created_at"].isoformat(),
            updated_at=conversation["updated_at"].isoformat()
        )
        
        message_responses = [
            MessageResponse(
                id=str(msg["_id"]),
                role=msg["role"],
                content=msg["content"],
                timestamp=msg["timestamp"].isoformat(),
                sources=msg.get("sources"),
                safety_warning=msg.get("safety_warning"),
                is_emergency=msg.get("is_emergency", False)
            )
            for msg in messages
        ]
        
        return ConversationHistoryResponse(
            conversation=conversation_response,
            messages=message_responses
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching conversation: {str(e)}"
        )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: str,
    user_id: str = Depends(get_current_user_id)
):
    """
    Delete a conversation and all its messages
    """
    conversations_collection = get_conversations_collection()
    messages_collection = get_messages_collection()
    
    try:
        # Verify conversation exists and belongs to user
        conversation = await conversations_collection.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id
        })
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Soft delete - mark as inactive
        await conversations_collection.update_one(
            {"_id": ObjectId(conversation_id)},
            {"$set": {"is_active": False, "updated_at": datetime.utcnow()}}
        )
        
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting conversation: {str(e)}"
        )


@router.post("/new", response_model=ConversationResponse)
async def create_conversation(user_id: str = Depends(get_current_user_id)):
    """
    Create a new conversation
    """
    conversations_collection = get_conversations_collection()
    
    try:
        new_conversation = {
            "user_id": user_id,
            "title": "New Conversation",
            "language": "en",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "message_count": 0,
            "is_active": True
        }
        
        result = await conversations_collection.insert_one(new_conversation)
        
        return ConversationResponse(
            id=str(result.inserted_id),
            title="New Conversation",
            language="en",
            message_count=0,
            created_at=new_conversation["created_at"].isoformat(),
            updated_at=new_conversation["updated_at"].isoformat()
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating conversation: {str(e)}"
        )
