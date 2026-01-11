'use client';

import { useState, useRef, KeyboardEvent } from 'react';
import { Send, Paperclip, X, FileText, Image as ImageIcon, File } from 'lucide-react';
import { clsx } from 'clsx';
import { useStore } from '@/lib/store';

interface UploadedFile {
  file: File;
  id: string;
  preview?: string;
}

interface ChatInputProps {
  onSend: (content: string, files: File[]) => void;
}

export default function ChatInput({ onSend }: ChatInputProps) {
  const { isTaskRunning, currentChatId } = useStore();
  const [input, setInput] = useState('');
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = () => {
    if (!input.trim() && files.length === 0) return;
    if (isTaskRunning) return;

    onSend(input.trim(), files.map(f => f.file));
    setInput('');
    setFiles([]);
    
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFiles = Array.from(e.target.files || []);
    
    const newFiles: UploadedFile[] = selectedFiles.map(file => ({
      file,
      id: Math.random().toString(36).substr(2, 9),
      preview: file.type.startsWith('image/') ? URL.createObjectURL(file) : undefined,
    }));
    
    setFiles(prev => [...prev, ...newFiles]);
    
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const removeFile = (id: string) => {
    setFiles(prev => {
      const file = prev.find(f => f.id === id);
      if (file?.preview) {
        URL.revokeObjectURL(file.preview);
      }
      return prev.filter(f => f.id !== id);
    });
  };

  const getFileIcon = (type: string) => {
    if (type.startsWith('image/')) return ImageIcon;
    if (type.includes('pdf') || type.includes('document')) return FileText;
    return File;
  };

  const handleTextareaChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    
    // Auto-resize
    const textarea = e.target;
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px';
  };

  // Show task running message
  if (isTaskRunning) {
    return (
      <div className="border-t border-surface-200 bg-white p-4">
        <div className="max-w-3xl mx-auto">
          <div className="bg-primary-50 border border-primary-200 rounded-xl p-4 text-center">
            <div className="flex items-center justify-center gap-2 text-primary-700 mb-2">
              <span className="flex gap-1">
                <span className="typing-dot w-2 h-2 bg-primary-500 rounded-full" />
                <span className="typing-dot w-2 h-2 bg-primary-500 rounded-full" />
                <span className="typing-dot w-2 h-2 bg-primary-500 rounded-full" />
              </span>
              <span className="font-medium">Task in progress</span>
            </div>
            <p className="text-sm text-primary-600">
              The task is running in the background. You can do other things and check results later.
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="border-t border-surface-200 bg-white p-4">
      <div className="max-w-3xl mx-auto">
        {/* File previews */}
        {files.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-3">
            {files.map((f) => {
              const FileIcon = getFileIcon(f.file.type);
              
              return (
                <div
                  key={f.id}
                  className="relative group bg-surface-100 rounded-lg p-2 flex items-center gap-2"
                >
                  {f.preview ? (
                    <img
                      src={f.preview}
                      alt={f.file.name}
                      className="w-10 h-10 object-cover rounded"
                    />
                  ) : (
                    <div className="w-10 h-10 bg-surface-200 rounded flex items-center justify-center">
                      <FileIcon size={20} className="text-surface-500" />
                    </div>
                  )}
                  <span className="text-sm text-surface-700 max-w-[120px] truncate">
                    {f.file.name}
                  </span>
                  <button
                    onClick={() => removeFile(f.id)}
                    className="p-1 hover:bg-surface-300 rounded-full"
                  >
                    <X size={14} className="text-surface-500" />
                  </button>
                </div>
              );
            })}
          </div>
        )}

        {/* Input area */}
        <div className="relative bg-surface-100 rounded-2xl border border-surface-200 focus-within:border-primary-500 focus-within:ring-2 focus-within:ring-primary-500/20 transition-all">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={handleTextareaChange}
            onKeyDown={handleKeyDown}
            placeholder={currentChatId ? "Ask anything..." : "Start a new chat to begin"}
            disabled={!currentChatId}
            rows={1}
            className="w-full bg-transparent px-4 py-3 pr-24 resize-none outline-none text-surface-800 placeholder:text-surface-400 disabled:opacity-50"
            style={{ minHeight: '48px', maxHeight: '200px' }}
          />

          <div className="absolute right-2 bottom-2 flex items-center gap-1">
            {/* File upload button */}
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={!currentChatId}
              className="p-2 hover:bg-surface-200 rounded-lg text-surface-500 disabled:opacity-50 disabled:cursor-not-allowed"
              title="Attach files"
            >
              <Paperclip size={20} />
            </button>

            {/* Send button */}
            <button
              onClick={handleSubmit}
              disabled={!currentChatId || (!input.trim() && files.length === 0)}
              className={clsx(
                'p-2 rounded-lg transition-colors',
                input.trim() || files.length > 0
                  ? 'bg-primary-600 text-white hover:bg-primary-700'
                  : 'bg-surface-200 text-surface-400 cursor-not-allowed'
              )}
            >
              <Send size={20} />
            </button>
          </div>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          multiple
          onChange={handleFileSelect}
          className="hidden"
          accept="image/*,.pdf,.doc,.docx,.txt,.csv,.json"
        />

        <p className="text-xs text-surface-400 text-center mt-2">
          Reasonflow can make mistakes. Please verify important information.
        </p>
      </div>
    </div>
  );
}

