from typing import Dict, List, Any
from database.config import SessionLocal
from database.models import Message

def get_session_history(conversation_id: int) -> List[Dict[str, str]]:
    """Retrieve chat history for a given conversation ID from the database."""
    with SessionLocal() as db:
        messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()).all()
        
        # We enforce token limit at retrieval time
        max_messages = 10
        recent_messages = messages[-max_messages:]
        
        # Ensure it starts with a user message if possible
        while recent_messages and recent_messages[0].role != "user":
            recent_messages.pop(0)

        return [{"role": msg.role, "content": msg.content} for msg in recent_messages]

def add_user_message(conversation_id: int, content: str, file_name: str = None, file_type: str = None, file_path: str = None) -> None:
    """Add a user message to the database."""
    from database.models import Attachment
    with SessionLocal() as db:
        msg = Message(conversation_id=conversation_id, role="user", content=content)
        db.add(msg)
        db.commit()
        db.refresh(msg)
        
        if file_name and file_path:
            att = Attachment(message_id=msg.id, file_name=file_name, file_type=file_type or "unknown", file_path=file_path)
            db.add(att)
            db.commit()

def add_assistant_message(conversation_id: int, content: str) -> None:
    """Add an assistant message to the database."""
    with SessionLocal() as db:
        msg = Message(conversation_id=conversation_id, role="assistant", content=content)
        db.add(msg)
        db.commit()

def clear_session(conversation_id: int) -> None:
    """Delete all messages for a conversation."""
    with SessionLocal() as db:
        db.query(Message).filter(Message.conversation_id == conversation_id).delete()
        db.commit()
