"""
MongoDB database connection management
"""
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
from app.core.config import settings

# Global database client and database instances
client: Optional[AsyncIOMotorClient] = None
database = None


async def connect_to_mongo():
    """
    Connect to MongoDB database
    """
    global client, database
    try:
        client = AsyncIOMotorClient(settings.MONGODB_URI)
        database = client[settings.MONGODB_DB_NAME]
        
        # Test connection
        await client.admin.command('ping')
        print(f"Connected to MongoDB: {settings.MONGODB_DB_NAME}")
        
    except Exception as e:
        print(f"Failed to connect to MongoDB: {e}")
        raise


async def close_mongo_connection():
    """
    Close MongoDB connection
    """
    global client
    if client:
        client.close()
        print("MongoDB connection closed")


def get_database():
    """
    Get database instance
    """
    return database


# Collection accessors
def get_users_collection():
    return database.users


def get_health_profiles_collection():
    return database.health_profiles


def get_chat_history_collection():
    return database.chat_history


def get_reports_collection():
    return database.reports


def get_medicines_collection():
    return database.medicines


def get_reminders_collection():
    return database.reminders


def get_healthcare_facilities_collection():
    return database.healthcare_facilities


def get_conversations_collection():
    return database.conversations


def get_messages_collection():
    return database.messages
