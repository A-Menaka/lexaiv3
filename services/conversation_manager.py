"""
Orchestrates the conversation flow: Memory -> RAG -> Prompt -> LLM -> Memory.
"""

from typing import Generator
from services.memory_service import add_user_message, add_assistant_message, get_session_history
from services.prompt_builder import build_messages
from services.streaming_llm_service import stream_generate_answer
from services.rag_service import retrieve_relevant_laws

def process_chat_stream(
    conversation_id: int, 
    user_query: str, 
    language: str = "english",
    file_name: str = None,
    file_type: str = None,
    file_path: str = None
) -> Generator[str, None, None]:
    """
    Main entry point for processing a chat message.
    Yields chunks of text from the LLM, and updates memory asynchronously.
    """
    # 1. Add user message to memory
    add_user_message(conversation_id, user_query, file_name, file_type, file_path)
    history = get_session_history(conversation_id)
    
    # 2. Contextualize query and retrieve (Simple approach: retrieve based on latest query)
    # Future enhancement: use LLM to summarize history into a search query.
    try:
        matches = retrieve_relevant_laws(user_query, top_k=3)
        if matches:
            context_lines = [f"{i+1}. {m.text} (Source: {m.source})" for i, m in enumerate(matches)]
            context = "\n".join(context_lines)
        else:
            context = "(No matching legal context found in local legal knowledge base.)"
    except Exception:
        context = "(Context unavailable due to retrieval error.)"
        
    # Append language preference implicitly to the user query string for the prompt
    lang_preference = f"\n[User preferred language for this response: {language.capitalize()}]"
    prompt_query = user_query + lang_preference
    
    # 3. Build messages
    # Exclude the very last user message from history when passing to build_messages
    # because build_messages adds the latest query manually with context.
    past_history = history[:-1] 
    messages = build_messages(prompt_query, context, past_history)
    
    # 4. Stream and accumulate
    full_response = ""
    for chunk in stream_generate_answer(messages):
        full_response += chunk
        yield chunk
        
    # 5. Save assistant response to memory
    add_assistant_message(conversation_id, full_response)
