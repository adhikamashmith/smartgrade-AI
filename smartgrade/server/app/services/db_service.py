from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorGridFSBucket
from pymongo.errors import DuplicateKeyError
from app.config import settings
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class Database:
    client: Optional[AsyncIOMotorClient] = None
    database = None
    fs_bucket: Optional[AsyncIOMotorGridFSBucket] = None


db = Database()


async def connect_to_mongo():
    """Establish connection to MongoDB"""
    try:
        db.client = AsyncIOMotorClient(settings.mongo_uri)
        db.database = db.client[settings.database_name]
        db.fs_bucket = AsyncIOMotorGridFSBucket(db.database)
        
        # Create indexes
        await db.database.users.create_index("email", unique=True)
        await db.database.exams.create_index("teacher_id")
        await db.database.submissions.create_index([("exam_id", 1), ("student_id", 1)])
        
        logger.info("Connected to MongoDB successfully")
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        raise


async def close_mongo_connection():
    """Close MongoDB connection"""
    if db.client:
        db.client.close()
        logger.info("MongoDB connection closed")


def get_database():
    """Dependency to get database instance"""
    return db.database


def get_fs_bucket():
    """Get GridFS bucket for file storage"""
    return db.fs_bucket


async def save_file_to_gridfs(file_data: bytes, filename: str, metadata: dict = None) -> str:
    """
    Save file to GridFS
    
    Args:
        file_data: Binary file data
        filename: Original filename
        metadata: Additional metadata dictionary
        
    Returns:
        str: GridFS file ID
    """
    try:
        file_id = await db.fs_bucket.upload_from_stream(
            filename,
            file_data,
            metadata=metadata or {}
        )
        return str(file_id)
    except Exception as e:
        logger.error(f"Error saving file to GridFS: {e}")
        raise


async def get_file_from_gridfs(file_id: str) -> bytes:
    """
    Retrieve file from GridFS
    
    Args:
        file_id: GridFS file ID
        
    Returns:
        bytes: File data
    """
    try:
        from bson import ObjectId
        grid_out = await db.fs_bucket.open_download_stream(ObjectId(file_id))
        contents = await grid_out.read()
        return contents
    except Exception as e:
        logger.error(f"Error retrieving file from GridFS: {e}")
        raise
