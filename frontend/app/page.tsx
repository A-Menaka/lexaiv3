"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "@/stores/useAuthStore";
import Sidebar from "@/components/Sidebar";
import ChatArea from "@/components/ChatArea";

export default function Home() {
  const router = useRouter();
  const { token, user } = useAuthStore();
  const [isSidebarOpen, setSidebarOpen] = useState(true);

  useEffect(() => {
    if (!token) {
      router.push("/login");
    }
  }, [token, router]);

  if (!token || !user) return null;

  return (
    <div className="flex h-screen bg-white dark:bg-zinc-950 overflow-hidden">
      <Sidebar isOpen={isSidebarOpen} toggleSidebar={() => setSidebarOpen(!isSidebarOpen)} />
      <div className="flex flex-1 flex-col transition-all duration-300">
        <ChatArea toggleSidebar={() => setSidebarOpen(!isSidebarOpen)} />
      </div>
    </div>
  );
}
