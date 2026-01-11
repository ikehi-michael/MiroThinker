'use client';

import { useEffect, useRef, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useStore, Message, Chat } from '@/lib/store';
import { authApi, chatApi, messageApi, fileApi } from '@/lib/api';
import Sidebar, { SidebarToggle } from '@/components/Sidebar';
import ChatMessage from '@/components/ChatMessage';
import ChatInput from '@/components/ChatInput';
import { Sparkles } from 'lucide-react';

export default function ChatPage() {
  const router = useRouter();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  const {
    isAuthenticated,
    accessToken,
    setUser,
    setChats,
    currentChatId,
    setCurrentChat,
    messages,
    setMessages,
    addMessage,
    updateLastMessage,
    updateLastMessageThinking,
    addChat,
    isLoading,
    setIsLoading,
    isTaskRunning,
    setIsTaskRunning,
    addToolCall,
    updateToolCall,
    clearToolCalls,
    clearThinking,
  } = useStore();

  // Auth check
  useEffect(() => {
    const checkAuth = async () => {
      const token = localStorage.getItem('accessToken');
      
      if (!token) {
        router.push('/login');
        return;
      }

      try {
        const user = await authApi.me(token);
        setUser(user, token);
      } catch {
        localStorage.removeItem('accessToken');
        localStorage.removeItem('refreshToken');
        router.push('/login');
      }
    };

    if (!isAuthenticated) {
      checkAuth();
    }
  }, [isAuthenticated, router, setUser]);

  // Load chats
  useEffect(() => {
    const loadChats = async () => {
      if (!accessToken) return;
      
      try {
        const response = await chatApi.list(accessToken);
        const formattedChats: Chat[] = response.chats.map(c => ({
          id: c.id,
          title: c.title,
          createdAt: new Date(c.created_at),
          updatedAt: new Date(c.updated_at),
          isRunning: c.is_running,
        }));
        setChats(formattedChats);
      } catch (err) {
        console.error('Failed to load chats:', err);
      }
    };

    loadChats();
  }, [accessToken, setChats]);

  // Load messages when chat changes
  useEffect(() => {
    const loadMessages = async () => {
      if (!accessToken || !currentChatId) {
        setMessages([]);
        return;
      }

      try {
        const response = await messageApi.list(accessToken, currentChatId);
        const formattedMessages: Message[] = response.messages.map(m => ({
          id: m.id,
          role: m.role,
          content: m.content,
          thinkingContent: m.thinking_content,
          createdAt: new Date(m.created_at),
        }));
        setMessages(formattedMessages);
      } catch (err) {
        console.error('Failed to load messages:', err);
      }
    };

    loadMessages();
  }, [accessToken, currentChatId, setMessages]);

  // Scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleNewChat = async () => {
    if (!accessToken || isTaskRunning) return;

    try {
      const response = await chatApi.create(accessToken);
      const newChat: Chat = {
        id: response.id,
        title: response.title,
        createdAt: new Date(response.created_at),
        updatedAt: new Date(response.updated_at),
        isRunning: false,
      };
      addChat(newChat);
      setCurrentChat(newChat.id);
      clearToolCalls();
      clearThinking();
    } catch (err) {
      console.error('Failed to create chat:', err);
    }
  };

  const handleSelectChat = (chatId: string) => {
    setCurrentChat(chatId);
    clearToolCalls();
    clearThinking();
  };

  const handleSendMessage = useCallback(async (content: string, files: File[]) => {
    if (!accessToken || !currentChatId) return;

    // Upload files first if any
    if (files.length > 0) {
      try {
        await fileApi.upload(accessToken, currentChatId, files);
      } catch (err) {
        console.error('Failed to upload files:', err);
      }
    }

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      createdAt: new Date(),
    };
    addMessage(userMessage);

    // Add placeholder assistant message
    const assistantMessage: Message = {
      id: (Date.now() + 1).toString(),
      role: 'assistant',
      content: '',
      thinkingContent: '[]',
      createdAt: new Date(),
    };
    addMessage(assistantMessage);

    setIsLoading(true);
    setIsTaskRunning(true);
    clearToolCalls();
    clearThinking();

    try {
      for await (const event of messageApi.sendStream(accessToken, currentChatId, content)) {
        switch (event.event) {
          case 'thinking':
            // Add thinking content to the message
            if (event.data.content) {
              updateLastMessageThinking(event.data.content);
            }
            break;
          
          case 'tool_call':
            // Add tool call as thinking step
            updateLastMessageThinking(`Using tool: ${event.data.tool_name}`);
            addToolCall({
              id: event.data.id || Date.now().toString(),
              toolName: event.data.tool_name,
              toolInput: JSON.stringify(event.data.tool_input),
              status: 'running',
            });
            break;
          
          case 'tool_result':
            updateToolCall(event.data.id, {
              toolOutput: JSON.stringify(event.data.result),
              status: event.data.error ? 'error' : 'completed',
            });
            break;
          
          case 'message':
            const delta = event.data.delta?.content || '';
            if (delta) {
              updateLastMessage(delta);
            }
            break;
          
          case 'done':
            // Update chat title if it's the first user message
            if (messages.length <= 1) {
              const title = content.slice(0, 40) + (content.length > 40 ? '...' : '');
              try {
                await chatApi.update(accessToken, currentChatId, title);
                const { renameChat } = useStore.getState();
                renameChat(currentChatId, title);
              } catch {
                // Ignore title update errors
              }
            }
            break;
          
          case 'error':
            console.error('Stream error:', event.data.error);
            updateLastMessage(`Error: ${event.data.error}`);
            break;
        }
      }
    } catch (err) {
      console.error('Failed to send message:', err);
      updateLastMessage('Failed to get response. Please try again.');
    } finally {
      setIsLoading(false);
      setIsTaskRunning(false);
    }
  }, [accessToken, currentChatId, messages.length, addMessage, updateLastMessage, updateLastMessageThinking, setIsLoading, setIsTaskRunning, addToolCall, updateToolCall, clearToolCalls, clearThinking]);

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-surface-50">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-primary-600">Reasonflow</h1>
          <p className="text-surface-500 mt-2">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex bg-white">
      {/* Sidebar */}
      <Sidebar onNewChat={handleNewChat} onSelectChat={handleSelectChat} />
      <SidebarToggle />

      {/* Main chat area */}
      <div className="flex-1 flex flex-col min-w-0">
        {currentChatId ? (
          <>
            {/* Messages */}
            <div className="flex-1 overflow-y-auto">
              {messages.length === 0 ? (
                <div className="h-full flex items-center justify-center">
                  <div className="text-center max-w-md px-4">
                    <div className="w-16 h-16 bg-primary-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                      <Sparkles className="w-8 h-8 text-primary-600" />
                    </div>
                    <h2 className="text-xl font-semibold text-surface-800 mb-2">
                      How can I help you today?
                    </h2>
                    <p className="text-surface-500">
                      Ask me anything. I can search the web, analyze data, run code, and much more.
                    </p>
                  </div>
                </div>
              ) : (
                <div className="py-4">
                  {messages.map((message, index) => (
                    <ChatMessage
                      key={message.id}
                      message={message}
                      isStreaming={
                        isLoading &&
                        index === messages.length - 1 &&
                        message.role === 'assistant'
                      }
                    />
                  ))}
                  <div ref={messagesEndRef} />
                </div>
              )}
            </div>

            {/* Input */}
            <ChatInput onSend={handleSendMessage} />
          </>
        ) : (
          /* Empty state - no chat selected */
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center max-w-md px-4">
              <div className="w-20 h-20 bg-gradient-to-br from-primary-400 to-primary-600 rounded-2xl flex items-center justify-center mx-auto mb-6 shadow-lg">
                <Sparkles className="w-10 h-10 text-white" />
              </div>
              <h1 className="text-2xl font-bold text-surface-800 mb-3">
                Welcome to Reasonflow
              </h1>
              <p className="text-surface-500 mb-6">
                Research Deep. Uncover the Future.
              </p>
              <button
                onClick={handleNewChat}
                className="px-6 py-3 bg-primary-600 text-white font-medium rounded-xl hover:bg-primary-700 transition-colors"
              >
                Start a new chat
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
