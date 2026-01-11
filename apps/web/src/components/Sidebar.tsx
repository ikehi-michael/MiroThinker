'use client';

import { useState } from 'react';
import { 
  Plus, 
  MessageSquare, 
  MoreHorizontal, 
  Pencil, 
  Copy, 
  Trash2,
  PanelLeftClose,
  PanelLeft,
  LogOut
} from 'lucide-react';
import { clsx } from 'clsx';
import { useStore, Chat } from '@/lib/store';
import { chatApi } from '@/lib/api';

interface SidebarProps {
  onNewChat: () => void;
  onSelectChat: (chatId: string) => void;
}

export default function Sidebar({ onNewChat, onSelectChat }: SidebarProps) {
  const {
    sidebarOpen,
    toggleSidebar,
    chats,
    currentChatId,
    isTaskRunning,
    accessToken,
    renameChat,
    deleteChat,
    addChat,
    logout,
    user,
  } = useStore();

  const [menuOpen, setMenuOpen] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState('');

  const handleRename = async (chatId: string) => {
    if (!accessToken || !editTitle.trim()) return;
    
    try {
      await chatApi.update(accessToken, chatId, editTitle.trim());
      renameChat(chatId, editTitle.trim());
    } catch (err) {
      console.error('Failed to rename:', err);
    }
    
    setEditingId(null);
    setEditTitle('');
  };

  const handleDelete = async (chatId: string) => {
    if (!accessToken) return;
    
    try {
      await chatApi.delete(accessToken, chatId);
      deleteChat(chatId);
    } catch (err) {
      console.error('Failed to delete:', err);
    }
    
    setMenuOpen(null);
  };

  const handleCopy = async (chatId: string) => {
    if (!accessToken) return;
    
    try {
      const newChat = await chatApi.copy(accessToken, chatId);
      addChat({
        id: newChat.id,
        title: newChat.title,
        createdAt: new Date(newChat.created_at),
        updatedAt: new Date(newChat.updated_at),
        isRunning: false,
      });
    } catch (err) {
      console.error('Failed to copy:', err);
    }
    
    setMenuOpen(null);
  };

  const startEdit = (chat: Chat) => {
    setEditingId(chat.id);
    setEditTitle(chat.title);
    setMenuOpen(null);
  };

  return (
    <div
      className={clsx(
        'h-screen bg-surface-50 border-r border-surface-200 flex flex-col transition-sidebar',
        sidebarOpen ? 'w-64' : 'w-0 overflow-hidden'
      )}
    >
      {/* Header */}
      <div className="p-3 border-b border-surface-200 flex items-center justify-between">
        <button
          onClick={onNewChat}
          disabled={isTaskRunning}
          className={clsx(
            'flex-1 flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
            isTaskRunning 
              ? 'bg-surface-100 text-surface-400 cursor-not-allowed' 
              : 'bg-primary-600 text-white hover:bg-primary-700'
          )}
        >
          <Plus size={18} />
          New chat
        </button>
        <button
          onClick={toggleSidebar}
          className="ml-2 p-2 hover:bg-surface-200 rounded-lg text-surface-500"
        >
          <PanelLeftClose size={18} />
        </button>
      </div>

      {/* Chat list */}
      <div className="flex-1 overflow-y-auto py-2">
        {chats.map((chat) => (
          <div
            key={chat.id}
            className={clsx(
              'mx-2 mb-1 rounded-lg group relative',
              currentChatId === chat.id ? 'bg-surface-200' : 'hover:bg-surface-100'
            )}
          >
            {editingId === chat.id ? (
              <form 
                onSubmit={(e) => { e.preventDefault(); handleRename(chat.id); }}
                className="p-2"
              >
                <input
                  autoFocus
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  onBlur={() => handleRename(chat.id)}
                  className="w-full px-2 py-1 text-sm rounded border border-primary-500 outline-none"
                />
              </form>
            ) : (
              <button
                onClick={() => onSelectChat(chat.id)}
                className="w-full text-left px-3 py-2.5 flex items-center gap-2"
              >
                <MessageSquare size={16} className="text-surface-400 shrink-0" />
                <span className="text-sm text-surface-700 truncate flex-1">
                  {chat.title}
                </span>
                {chat.isRunning && (
                  <span className="w-2 h-2 bg-primary-500 rounded-full animate-pulse" />
                )}
              </button>
            )}

            {/* Actions menu button */}
            {!editingId && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  setMenuOpen(menuOpen === chat.id ? null : chat.id);
                }}
                className={clsx(
                  'absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded',
                  'opacity-0 group-hover:opacity-100 hover:bg-surface-300',
                  menuOpen === chat.id && 'opacity-100'
                )}
              >
                <MoreHorizontal size={16} className="text-surface-500" />
              </button>
            )}

            {/* Dropdown menu */}
            {menuOpen === chat.id && (
              <div className="absolute right-2 top-full mt-1 z-10 bg-white rounded-lg shadow-lg border border-surface-200 py-1 min-w-[140px]">
                <button
                  onClick={() => startEdit(chat)}
                  className="w-full px-3 py-2 text-left text-sm hover:bg-surface-100 flex items-center gap-2"
                >
                  <Pencil size={14} />
                  Rename
                </button>
                <button
                  onClick={() => handleCopy(chat.id)}
                  className="w-full px-3 py-2 text-left text-sm hover:bg-surface-100 flex items-center gap-2"
                >
                  <Copy size={14} />
                  Duplicate
                </button>
                <button
                  onClick={() => handleDelete(chat.id)}
                  className="w-full px-3 py-2 text-left text-sm hover:bg-surface-100 flex items-center gap-2 text-red-600"
                >
                  <Trash2 size={14} />
                  Delete
                </button>
              </div>
            )}
          </div>
        ))}

        {chats.length === 0 && (
          <div className="px-4 py-8 text-center text-surface-400 text-sm">
            No chats yet. Start a new conversation!
          </div>
        )}
      </div>

      {/* User section */}
      <div className="p-3 border-t border-surface-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 min-w-0">
            <div className="w-8 h-8 rounded-full bg-primary-100 text-primary-600 flex items-center justify-center text-sm font-medium shrink-0">
              {user?.name?.[0] || user?.email?.[0] || '?'}
            </div>
            <span className="text-sm text-surface-700 truncate">
              {user?.name || user?.email}
            </span>
          </div>
          <button
            onClick={logout}
            className="p-2 hover:bg-surface-200 rounded-lg text-surface-500"
            title="Sign out"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}

// Collapse toggle for when sidebar is closed
export function SidebarToggle() {
  const { sidebarOpen, toggleSidebar } = useStore();

  if (sidebarOpen) return null;

  return (
    <button
      onClick={toggleSidebar}
      className="fixed left-4 top-4 z-20 p-2 bg-white hover:bg-surface-100 rounded-lg shadow-lg border border-surface-200"
    >
      <PanelLeft size={18} className="text-surface-600" />
    </button>
  );
}

