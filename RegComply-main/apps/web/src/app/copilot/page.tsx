"use client";
import { useEffect, useState, useRef, useCallback } from "react";
import Link from "next/link";
import {
  MessageSquare, Plus, Send, Loader2, Trash2, Bot, User,
  Sparkles, ExternalLink, ChevronRight, Building2,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import { cn, formatRelativeDate } from "@/lib/utils";
import type { Conversation, Message, Entity } from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Source {
  obligation_id: string;
  obligation_title: string;
  regulation_title: string;
  regulation_id: string;
  jurisdiction?: string;
  severity?: string;
}

export default function CopilotPage() {
  const { user, token } = useAuthStore();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [streamContent, setStreamContent] = useState("");
  const [sources, setSources] = useState<Source[]>([]);
  const [suggestedPrompts, setSuggestedPrompts] = useState<string[]>([]);
  const [entities, setEntities] = useState<Entity[]>([]);
  const [selectedEntityId, setSelectedEntityId] = useState<string | undefined>();
  const [showSidebar, setShowSidebar] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Load conversations and entities
  useEffect(() => {
    api.getConversations(selectedEntityId).then(setConversations).catch(() => {});
    api.getEntities().then((r) => setEntities(r.items)).catch(() => {});
    api.getSuggestedPrompts(selectedEntityId).then((r) => setSuggestedPrompts(r.prompts)).catch(() => {});
  }, [selectedEntityId]);

  // Load messages when conversation changes
  useEffect(() => {
    if (activeConvId) {
      api.getMessages(activeConvId).then(setMessages).catch(() => {});
      setSources([]);
    } else {
      setMessages([]);
      setSources([]);
    }
  }, [activeConvId]);

  // Scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamContent]);

  const handleNewConversation = async () => {
    const conv = await api.createConversation({
      entity_id: selectedEntityId,
      title: "New conversation",
    });
    setConversations((prev) => [conv, ...prev]);
    setActiveConvId(conv.id);
    setMessages([]);
    setSources([]);
    inputRef.current?.focus();
  };

  const handleDeleteConversation = async (id: string) => {
    await api.deleteConversation(id);
    setConversations((prev) => prev.filter((c) => c.id !== id));
    if (activeConvId === id) {
      setActiveConvId(null);
      setMessages([]);
    }
  };

  const handleSend = async (content?: string) => {
    const messageContent = content || input.trim();
    if (!messageContent || streaming) return;

    let convId = activeConvId;

    // Create conversation if none active
    if (!convId) {
      const conv = await api.createConversation({
        entity_id: selectedEntityId,
      });
      setConversations((prev) => [conv, ...prev]);
      convId = conv.id;
      setActiveConvId(conv.id);
    }

    // Optimistically add user message
    const userMsg: Message = {
      id: `temp-${Date.now()}`,
      conversation_id: convId,
      role: "user",
      content: messageContent,
      sources: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setStreaming(true);
    setStreamContent("");
    setSources([]);

    // Stream response via SSE
    try {
      const response = await fetch(
        `${API_URL}/api/copilot/conversations/${convId}/messages`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ content: messageContent }),
        }
      );

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let fullContent = "";
      let parsedSources: Source[] = [];

      if (reader) {
        let buffer = "";
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() || "";

          for (const line of lines) {
            if (line.startsWith("data: ")) {
              const data = line.slice(6);
              try {
                const parsed = JSON.parse(data);
                if (parsed.content) {
                  fullContent += parsed.content;
                  setStreamContent(fullContent);
                }
              } catch {
                // Try parsing as sources array
                try {
                  const arr = JSON.parse(data);
                  if (Array.isArray(arr) && arr.length > 0 && arr[0].obligation_id) {
                    parsedSources = arr;
                    setSources(arr);
                  }
                } catch {
                  // ignore
                }
              }
            }
          }
        }
      }

      // Add assistant message to state
      if (fullContent) {
        const assistantMsg: Message = {
          id: `temp-assistant-${Date.now()}`,
          conversation_id: convId,
          role: "assistant",
          content: fullContent,
          sources: parsedSources,
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, assistantMsg]);
      }

      // Update conversation title in sidebar
      setConversations((prev) =>
        prev.map((c) =>
          c.id === convId ? { ...c, title: messageContent.slice(0, 80), last_message: fullContent.slice(0, 100) } : c
        )
      );
    } catch (err) {
      console.error("Copilot error:", err);
    } finally {
      setStreaming(false);
      setStreamContent("");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex h-[calc(100vh-7rem)] -m-4 sm:-m-6">
      {/* Conversation sidebar */}
      {showSidebar && (
        <div className="w-72 border-r border-slate-800 flex flex-col bg-slate-950 shrink-0">
          <div className="p-3 border-b border-slate-800">
            <button
              onClick={handleNewConversation}
              className="w-full flex items-center justify-center gap-2 px-3 py-2 bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium rounded-lg transition-colors"
            >
              <Plus className="h-4 w-4" /> New Chat
            </button>
          </div>

          {/* Entity filter */}
          <div className="p-3 border-b border-slate-800">
            <select
              value={selectedEntityId || ""}
              onChange={(e) => {
                setSelectedEntityId(e.target.value || undefined);
                setActiveConvId(null);
              }}
              className="w-full px-2 py-1.5 bg-slate-800 border border-slate-700 rounded-md text-xs text-white focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value="">All entities</option>
              {entities.map((e) => (
                <option key={e.id} value={e.id}>{e.name}</option>
              ))}
            </select>
          </div>

          {/* Conversation list */}
          <div className="flex-1 overflow-y-auto">
            {conversations.length === 0 ? (
              <div className="p-4 text-center text-slate-500 text-sm">
                No conversations yet
              </div>
            ) : (
              conversations.map((conv) => (
                <div
                  key={conv.id}
                  className={cn(
                    "group flex items-center justify-between px-3 py-3 border-b border-slate-800/50 cursor-pointer transition-colors",
                    activeConvId === conv.id ? "bg-slate-800/50" : "hover:bg-slate-800/30"
                  )}
                  onClick={() => setActiveConvId(conv.id)}
                >
                  <div className="min-w-0 flex-1">
                    <p className="text-sm text-white truncate">{conv.title || "New conversation"}</p>
                    <p className="text-xs text-slate-500 truncate mt-0.5">
                      {conv.last_message || formatRelativeDate(conv.created_at)}
                    </p>
                  </div>
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDeleteConversation(conv.id); }}
                    className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-red-400 transition-all"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Chat area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && !streaming ? (
            <EmptyState
              suggestedPrompts={suggestedPrompts}
              onPromptClick={(p) => handleSend(p)}
              entityName={entities.find((e) => e.id === selectedEntityId)?.name}
            />
          ) : (
            <>
              {messages.map((msg) => (
                <ChatMessage key={msg.id} message={msg} />
              ))}
              {streaming && streamContent && (
                <div className="flex gap-3">
                  <div className="h-8 w-8 rounded-full bg-blue-500/20 flex items-center justify-center shrink-0 mt-1">
                    <Bot className="h-4 w-4 text-blue-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="prose prose-invert prose-sm max-w-none">
                      <p className="whitespace-pre-wrap text-slate-300">{streamContent}</p>
                    </div>
                    <div className="flex items-center gap-1 mt-2">
                      <Loader2 className="h-3 w-3 text-blue-400 animate-spin" />
                      <span className="text-xs text-slate-500">Thinking...</span>
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Sources bar */}
        {sources.length > 0 && (
          <div className="px-4 py-2 border-t border-slate-800 bg-slate-900/50">
            <p className="text-xs text-slate-500 mb-1.5">Sources cited:</p>
            <div className="flex gap-2 flex-wrap">
              {sources.map((s) => (
                <Link
                  key={s.obligation_id}
                  href={`/obligations/${s.obligation_id}`}
                  className="inline-flex items-center gap-1 px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded text-xs text-slate-300 transition-colors"
                >
                  {s.jurisdiction && (
                    <span className="text-blue-400 font-medium">{s.jurisdiction}</span>
                  )}
                  <span className="truncate max-w-[200px]">{s.obligation_title}</span>
                  <ExternalLink className="h-3 w-3 shrink-0 text-slate-500" />
                </Link>
              ))}
            </div>
          </div>
        )}

        {/* Input */}
        <div className="p-4 border-t border-slate-800">
          <div className="flex gap-2">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about regulations, obligations, or compliance status..."
              rows={1}
              className="flex-1 px-4 py-3 bg-slate-800 border border-slate-700 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none text-sm"
              disabled={streaming}
            />
            <button
              onClick={() => handleSend()}
              disabled={!input.trim() || streaming}
              className="px-4 py-3 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg transition-colors"
            >
              {streaming ? (
                <Loader2 className="h-5 w-5 animate-spin" />
              ) : (
                <Send className="h-5 w-5" />
              )}
            </button>
          </div>
          <p className="text-xs text-slate-600 mt-2 text-center">
            RegComply AI provides regulatory information only — not legal advice.
          </p>
        </div>
      </div>
    </div>
  );
}

function ChatMessage({ message }: { message: Message }) {
  const isUser = message.role === "user";

  return (
    <div className={cn("flex gap-3", isUser && "justify-end")}>
      {!isUser && (
        <div className="h-8 w-8 rounded-full bg-blue-500/20 flex items-center justify-center shrink-0 mt-1">
          <Bot className="h-4 w-4 text-blue-400" />
        </div>
      )}
      <div className={cn("max-w-[80%] min-w-0", isUser ? "order-first" : "")}>
        <div
          className={cn(
            "rounded-lg px-4 py-3 text-sm",
            isUser
              ? "bg-blue-600 text-white ml-auto"
              : "bg-slate-800 text-slate-300"
          )}
        >
          <p className="whitespace-pre-wrap">{message.content}</p>
        </div>

        {/* Sources on assistant messages */}
        {!isUser && message.sources && Array.isArray(message.sources) && message.sources.length > 0 && (
          <div className="mt-2 flex gap-1.5 flex-wrap">
            {(message.sources as Source[]).map((s) => (
              <Link
                key={s.obligation_id}
                href={`/obligations/${s.obligation_id}`}
                className="inline-flex items-center gap-1 px-2 py-0.5 bg-slate-800/50 hover:bg-slate-700 rounded text-xs text-slate-400 transition-colors"
              >
                <span className="truncate max-w-[150px]">{s.obligation_title}</span>
                <ExternalLink className="h-2.5 w-2.5" />
              </Link>
            ))}
          </div>
        )}
      </div>
      {isUser && (
        <div className="h-8 w-8 rounded-full bg-slate-700 flex items-center justify-center shrink-0 mt-1">
          <User className="h-4 w-4 text-slate-300" />
        </div>
      )}
    </div>
  );
}

function EmptyState({
  suggestedPrompts,
  onPromptClick,
  entityName,
}: {
  suggestedPrompts: string[];
  onPromptClick: (prompt: string) => void;
  entityName?: string;
}) {
  return (
    <div className="flex-1 flex items-center justify-center">
      <div className="max-w-lg text-center">
        <div className="h-16 w-16 rounded-2xl bg-blue-500/10 flex items-center justify-center mx-auto mb-6">
          <Sparkles className="h-8 w-8 text-blue-400" />
        </div>
        <h2 className="text-xl font-semibold text-white mb-2">
          AI Copilot
        </h2>
        <p className="text-slate-400 mb-8">
          Ask questions about regulatory obligations, compliance status, and deadlines.
          {entityName && (
            <span className="block mt-1 text-blue-400">
              Scoped to: {entityName}
            </span>
          )}
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          {suggestedPrompts.slice(0, 6).map((prompt) => (
            <button
              key={prompt}
              onClick={() => onPromptClick(prompt)}
              className="flex items-center gap-2 px-4 py-3 bg-slate-800/50 hover:bg-slate-800 border border-slate-700 rounded-lg text-left text-sm text-slate-300 hover:text-white transition-colors"
            >
              <ChevronRight className="h-4 w-4 text-blue-400 shrink-0" />
              <span className="line-clamp-2">{prompt}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
