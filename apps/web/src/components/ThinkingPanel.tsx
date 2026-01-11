'use client';

import { X, ChevronDown, ChevronRight, Search, Code, Globe, FileText, Terminal } from 'lucide-react';
import { clsx } from 'clsx';
import { useState } from 'react';
import { useStore, ToolCall } from '@/lib/store';

const toolIcons: Record<string, React.ElementType> = {
  google_search: Search,
  web_search: Search,
  scrape_url: Globe,
  read_file: FileText,
  python_execute: Code,
  code_sandbox: Terminal,
  default: Terminal,
};

function ToolCallItem({ toolCall }: { toolCall: ToolCall }) {
  const [expanded, setExpanded] = useState(false);
  const Icon = toolIcons[toolCall.toolName] || toolIcons.default;

  return (
    <div className="border border-surface-200 rounded-lg overflow-hidden animate-slide-in">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-3 py-2 flex items-center gap-2 hover:bg-surface-50 text-left"
      >
        <div className={clsx(
          'w-6 h-6 rounded flex items-center justify-center shrink-0',
          toolCall.status === 'running' && 'bg-yellow-100 text-yellow-600',
          toolCall.status === 'completed' && 'bg-green-100 text-green-600',
          toolCall.status === 'error' && 'bg-red-100 text-red-600',
          toolCall.status === 'pending' && 'bg-surface-100 text-surface-600',
        )}>
          <Icon size={14} />
        </div>
        <span className="flex-1 text-sm font-medium text-surface-700 truncate">
          {formatToolName(toolCall.toolName)}
        </span>
        {toolCall.status === 'running' && (
          <span className="text-xs text-yellow-600 font-medium">Running...</span>
        )}
        {expanded ? (
          <ChevronDown size={16} className="text-surface-400" />
        ) : (
          <ChevronRight size={16} className="text-surface-400" />
        )}
      </button>

      {expanded && (
        <div className="px-3 pb-3 space-y-2">
          {toolCall.toolInput && (
            <div>
              <p className="text-xs font-medium text-surface-500 mb-1">Input</p>
              <pre className="text-xs bg-surface-50 p-2 rounded overflow-x-auto max-h-32">
                {formatJson(toolCall.toolInput)}
              </pre>
            </div>
          )}
          {toolCall.toolOutput && (
            <div>
              <p className="text-xs font-medium text-surface-500 mb-1">Output</p>
              <pre className="text-xs bg-surface-50 p-2 rounded overflow-x-auto max-h-48">
                {formatJson(toolCall.toolOutput)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function formatToolName(name: string): string {
  return name
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatJson(str: string): string {
  try {
    const parsed = JSON.parse(str);
    return JSON.stringify(parsed, null, 2);
  } catch {
    return str;
  }
}

export default function ThinkingPanel() {
  const { thinkingPanelOpen, toggleThinkingPanel, currentToolCalls, isTaskRunning } = useStore();

  if (!thinkingPanelOpen) return null;

  return (
    <div className="w-80 h-full bg-white border-l border-surface-200 flex flex-col">
      {/* Header */}
      <div className="px-4 py-3 border-b border-surface-200 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <h3 className="font-semibold text-surface-800">Thinking Process</h3>
          {isTaskRunning && (
            <span className="flex items-center gap-1 text-xs text-primary-600 font-medium">
              <span className="w-1.5 h-1.5 bg-primary-500 rounded-full animate-pulse" />
              Active
            </span>
          )}
        </div>
        <button
          onClick={toggleThinkingPanel}
          className="p-1 hover:bg-surface-100 rounded"
        >
          <X size={18} className="text-surface-500" />
        </button>
      </div>

      {/* Tool calls list */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {currentToolCalls.length === 0 ? (
          <div className="text-center py-8 text-surface-400 text-sm">
            {isTaskRunning ? (
              <div className="space-y-2">
                <div className="flex justify-center gap-1">
                  <span className="typing-dot w-2 h-2 bg-surface-400 rounded-full" />
                  <span className="typing-dot w-2 h-2 bg-surface-400 rounded-full" />
                  <span className="typing-dot w-2 h-2 bg-surface-400 rounded-full" />
                </div>
                <p>Waiting for tool calls...</p>
              </div>
            ) : (
              <p>No thinking process to display</p>
            )}
          </div>
        ) : (
          currentToolCalls.map((tc) => (
            <ToolCallItem key={tc.id} toolCall={tc} />
          ))
        )}
      </div>

      {/* Footer stats */}
      {currentToolCalls.length > 0 && (
        <div className="px-4 py-2 border-t border-surface-200 bg-surface-50">
          <p className="text-xs text-surface-500">
            {currentToolCalls.length} tool call{currentToolCalls.length !== 1 ? 's' : ''}
            {' • '}
            {currentToolCalls.filter(tc => tc.status === 'completed').length} completed
          </p>
        </div>
      )}
    </div>
  );
}

// Toggle button for when panel is closed
export function ThinkingPanelToggle() {
  const { thinkingPanelOpen, toggleThinkingPanel, currentToolCalls, isTaskRunning } = useStore();

  if (thinkingPanelOpen) return null;

  const hasActivity = isTaskRunning || currentToolCalls.length > 0;

  return (
    <button
      onClick={toggleThinkingPanel}
      className={clsx(
        'fixed right-4 top-4 z-20 px-3 py-2 rounded-lg shadow-lg border flex items-center gap-2 text-sm font-medium transition-colors',
        hasActivity 
          ? 'bg-primary-50 border-primary-200 text-primary-700 hover:bg-primary-100'
          : 'bg-white border-surface-200 text-surface-600 hover:bg-surface-50'
      )}
    >
      <Terminal size={16} />
      <span>Thinking</span>
      {isTaskRunning && (
        <span className="w-2 h-2 bg-primary-500 rounded-full animate-pulse" />
      )}
      {currentToolCalls.length > 0 && (
        <span className="px-1.5 py-0.5 bg-surface-200 rounded text-xs">
          {currentToolCalls.length}
        </span>
      )}
    </button>
  );
}

