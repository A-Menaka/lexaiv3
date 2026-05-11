"use client";

import { useState, useRef, useEffect } from "react";
import { useChatStore } from "@/stores/useChatStore";
import { useAuthStore } from "@/stores/useAuthStore";
import { PanelLeft, Paperclip, Mic, Send } from "lucide-react";
import ReactMarkdown from "react-markdown";
import api from "@/lib/api";

interface ChatAreaProps {
  toggleSidebar: () => void;
}

export default function ChatArea({ toggleSidebar }: ChatAreaProps) {
  const { messages, activeConversationId, addMessage, appendStreamChunk, setConversations, conversations, setActiveConversationId } = useChatStore();
  const { token } = useAuthStore();
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Scroll to bottom on new message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!input.trim() || loading) return;
    
    let currentConversationId = activeConversationId;
    setLoading(true);

    try {
      if (!currentConversationId) {
        const res = await api.post("/conversations/", { title: input.substring(0, 30) + "..." });
        currentConversationId = res.data.id;
        setConversations([res.data, ...conversations]);
        setActiveConversationId(currentConversationId);
      }

      const userMsg = input;
      setInput("");
      addMessage({ id: Date.now(), role: "user", content: userMsg });

      const response = await fetch("http://localhost:8000/text-query", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({
          conversation_id: currentConversationId,
          query: userMsg,
          language: "english",
          synthesize_speech: false,
        })
      });

      if (!response.body) throw new Error("No response body");
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let done = false;

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        if (value) {
          const chunkString = decoder.decode(value, { stream: true });
          const lines = chunkString.split('\n').filter(line => line.trim() !== '');
          for (const line of lines) {
            try {
              const data = JSON.parse(line);
              if (data.chunk) {
                appendStreamChunk(data.chunk);
              }
            } catch (e) {
              // Ignore parse errors from incomplete chunks or when JSON string is spread across chunks
            }
          }
        }
      }
    } catch (err) {
      console.error("Failed to send message", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex h-14 items-center border-b border-zinc-200 px-4 dark:border-zinc-800">
        <button onClick={toggleSidebar} className="mr-4 text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100">
          <PanelLeft size={20} />
        </button>
        <span className="font-medium text-zinc-900 dark:text-zinc-100">
          {activeConversationId ? `Conversation ${activeConversationId}` : "Select a conversation"}
        </span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 md:p-8">
        <div className="mx-auto max-w-3xl space-y-6">
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm md:text-base ${
                  msg.role === "user"
                    ? "bg-black text-white dark:bg-white dark:text-black"
                    : "bg-zinc-100 text-zinc-900 dark:bg-zinc-900 dark:text-zinc-100"
                }`}
              >
                {msg.role === "assistant" ? (
                  <div className="prose prose-sm dark:prose-invert">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </div>
                ) : (
                  msg.content
                )}
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input Composer */}
      <div className="p-4 bg-white dark:bg-zinc-950">
        <form onSubmit={handleSend} className="mx-auto max-w-3xl relative flex flex-col rounded-2xl border border-zinc-300 bg-white p-2 shadow-sm focus-within:ring-1 focus-within:ring-black dark:border-zinc-700 dark:bg-zinc-900 dark:focus-within:ring-white">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder="Type your legal issue..."
            className="max-h-32 min-h-[44px] w-full resize-none bg-transparent px-3 py-3 text-sm focus:outline-none dark:text-white"
            rows={1}
            disabled={loading}
          />
          <div className="flex items-center justify-between px-2 pb-1">
            <div className="flex items-center gap-1">
              <button type="button" className="rounded-full p-2 text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900 dark:hover:bg-zinc-800 dark:hover:text-zinc-100">
                <Paperclip size={18} />
              </button>
              <button type="button" className="rounded-full p-2 text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900 dark:hover:bg-zinc-800 dark:hover:text-zinc-100">
                <Mic size={18} />
              </button>
            </div>
            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="flex items-center justify-center gap-2 rounded-lg bg-black px-4 py-1.5 text-sm font-medium text-white transition-colors disabled:opacity-50 dark:bg-white dark:text-black min-w-[90px]"
            >
              {loading ? "Sending..." : "Send"}
              {!loading && <Send size={14} />}
            </button>
          </div>
        </form>
        <div className="mt-2 text-center text-xs text-zinc-500 dark:text-zinc-400">
          LexAI can make mistakes. Verify important legal information.
        </div>
      </div>
    </div>
  );
}
