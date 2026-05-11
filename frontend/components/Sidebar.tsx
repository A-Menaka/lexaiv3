"use client";

import { useEffect } from "react";
import { useAuthStore } from "@/stores/useAuthStore";
import { useChatStore } from "@/stores/useChatStore";
import api from "@/lib/api";
import { MessageSquare, Plus, Settings, LogOut, PanelLeftClose } from "lucide-react";
import { useRouter } from "next/navigation";

interface SidebarProps {
  isOpen: boolean;
  toggleSidebar: () => void;
}

export default function Sidebar({ isOpen, toggleSidebar }: SidebarProps) {
  const { user, logout } = useAuthStore();
  const { conversations, setConversations, setActiveConversationId, activeConversationId } = useChatStore();
  const router = useRouter();

  useEffect(() => {
    const fetchConversations = async () => {
      try {
        const res = await api.get("/conversations/");
        setConversations(res.data);
      } catch (err) {
        console.error("Failed to load conversations", err);
      }
    };
    fetchConversations();
  }, [setConversations]);

  const handleNewChat = async () => {
    try {
      const res = await api.post("/conversations/", { title: "New Conversation" });
      setConversations([res.data, ...conversations]);
      setActiveConversationId(res.data.id);
    } catch (err) {
      console.error("Failed to create conversation", err);
    }
  };

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  return (
    <div
      className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-zinc-50 border-r border-zinc-200 transition-transform duration-300 ease-in-out dark:bg-zinc-900 dark:border-zinc-800 md:relative ${
        isOpen ? "translate-x-0" : "-translate-x-full md:w-0 md:translate-x-0 md:opacity-0 md:overflow-hidden"
      }`}
    >
      <div className="flex items-center justify-between p-4">
        <button
          onClick={handleNewChat}
          className="flex w-full items-center gap-2 rounded-lg bg-black px-3 py-2 text-sm font-medium text-white transition-colors hover:bg-zinc-800 dark:bg-white dark:text-black dark:hover:bg-zinc-200"
        >
          <Plus size={16} />
          New Chat
        </button>
        <button onClick={toggleSidebar} className="md:hidden ml-2 text-zinc-500">
          <PanelLeftClose size={20} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-2">
        <h3 className="mb-2 px-2 text-xs font-semibold uppercase text-zinc-500 dark:text-zinc-400">Recent</h3>
        <div className="space-y-1">
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => setActiveConversationId(conv.id)}
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                activeConversationId === conv.id
                  ? "bg-zinc-200 text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100"
                  : "text-zinc-600 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800/50"
              }`}
            >
              <MessageSquare size={16} />
              <span className="truncate">{conv.title}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="p-4 border-t border-zinc-200 dark:border-zinc-800">
        <div className="flex items-center gap-3 mb-4 px-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-100 text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-400 font-medium">
            {user?.username?.[0]?.toUpperCase()}
          </div>
          <div className="flex flex-col text-sm overflow-hidden">
            <span className="font-medium text-zinc-900 dark:text-zinc-100">{user?.username}</span>
            <span className="text-xs text-zinc-500 truncate">{user?.email}</span>
          </div>
        </div>
        
        <button className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-zinc-600 transition-colors hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800/50">
          <Settings size={16} />
          Settings
        </button>
        <button onClick={handleLogout} className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-zinc-600 transition-colors hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800/50">
          <LogOut size={16} />
          Log out
        </button>
      </div>
    </div>
  );
}
