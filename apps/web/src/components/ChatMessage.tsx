'use client';

import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import remarkGfm from 'remark-gfm';
import { ChevronDown, ChevronUp, Brain, Zap, CheckCircle2, Code, Search, Globe } from 'lucide-react';
import { useState, useMemo } from 'react';
import { clsx } from 'clsx';
import { Message } from '@/lib/store';

interface ChatMessageProps {
  message: Message;
  isStreaming?: boolean;
  thinkingContent?: string;
}

interface ThinkingStep {
  type: 'thinking' | 'tool' | 'result';
  content: string;
  toolName?: string;
  status?: 'running' | 'completed' | 'error';
}

export default function ChatMessage({ message, isStreaming, thinkingContent }: ChatMessageProps) {
  const [thinkingExpanded, setThinkingExpanded] = useState(true);
  const isUser = message.role === 'user';

  // Parse thinking content into structured steps
  const thinkingSteps = useMemo(() => {
    const rawThinking = thinkingContent || message.thinkingContent;
    if (!rawThinking) return [];
    
    const steps: ThinkingStep[] = [];
    
    // Noise patterns to filter out
    const noisePatterns = [
      /^thinking\.\.\.?$/i,
      /^preparing response\.\.\.?$/i,
      /^processing\.\.\.?$/i,
      /^analyzing\.\.\.?$/i,
      /^active$/i,
      /^starting:?\s*(main)?$/i,
      /^summary$/i,
    ];
    
    const isNoise = (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || trimmed.length < 3) return true;
      return noisePatterns.some(pattern => pattern.test(trimmed));
    };
    
    // Try to parse as JSON array first
    try {
      const parsed = JSON.parse(rawThinking);
      if (Array.isArray(parsed)) {
        for (const item of parsed) {
          const content = typeof item === 'string' ? item : item.content;
          if (content && !isNoise(content)) {
            steps.push(parseThinkingLine(content));
          }
        }
        return mergeConsecutiveThinking(steps);
      }
    } catch {
      // Not JSON, treat as newline-separated text
    }
    
    // Parse as newline-separated text
    const lines = rawThinking.split('\n').filter((l: string) => l.trim() && !isNoise(l));
    for (const line of lines) {
      steps.push(parseThinkingLine(line));
    }
    
    return mergeConsecutiveThinking(steps);
  }, [thinkingContent, message.thinkingContent]);

  // Process content for math rendering
  const processedContent = useMemo(() => {
    return preprocessMathContent(message.content);
  }, [message.content]);

  return (
    <div className="py-6 animate-fade-in">
      {/* Centered container like ChatGPT */}
      <div className="max-w-3xl mx-auto px-4">
        {isUser ? (
          /* User message - right aligned with bubble */
          <div className="flex justify-end">
            <div className="bg-gradient-to-r from-teal-600 to-teal-500 text-white px-5 py-3 rounded-2xl rounded-br-sm max-w-[85%] shadow-sm">
              <p className="whitespace-pre-wrap leading-relaxed">{message.content}</p>
            </div>
          </div>
        ) : (
          /* Assistant message - full width with structured layout */
          <div className="space-y-4">
            {/* Thinking Process - Collapsible */}
            {(thinkingSteps.length > 0 || isStreaming) && (
              <div className="bg-gradient-to-r from-slate-50 to-gray-50 border border-slate-200 rounded-xl overflow-hidden">
                <button
                  onClick={() => setThinkingExpanded(!thinkingExpanded)}
                  className="w-full px-4 py-3 flex items-center justify-between hover:bg-slate-100/50 transition-colors"
                >
                  <div className="flex items-center gap-2">
                    <div className="w-7 h-7 rounded-lg bg-purple-100 flex items-center justify-center">
                      <Brain size={16} className="text-purple-600" />
                    </div>
                    <span className="font-medium text-slate-700">
                      {thinkingExpanded ? 'Hide' : 'Show'} thinking trajectory
                    </span>
                    {isStreaming && (
                      <span className="flex items-center gap-1.5 text-sm text-purple-600 ml-2">
                        <span className="w-1.5 h-1.5 bg-purple-500 rounded-full animate-pulse" />
                        Active
                      </span>
                    )}
                  </div>
                  {thinkingExpanded ? (
                    <ChevronUp size={18} className="text-slate-400" />
                  ) : (
                    <ChevronDown size={18} className="text-slate-400" />
                  )}
                </button>

                {thinkingExpanded && (
                  <div className="px-4 pb-4">
                    <div className="bg-white rounded-lg border border-slate-200 divide-y divide-slate-100">
                      {/* Thinking Process Header */}
                      <div className="px-4 py-3 bg-slate-50 rounded-t-lg">
                        <h4 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
                          <Zap size={14} className="text-amber-500" />
                          Thinking Process
                        </h4>
                      </div>
                      
                      {/* Thinking Steps */}
                      <div className="p-4 space-y-3 max-h-[400px] overflow-y-auto">
                        {thinkingSteps.map((step, idx) => (
                          <ThinkingStepDisplay key={idx} step={step} />
                        ))}
                        
                        {isStreaming && thinkingSteps.length === 0 && (
                          <div className="flex items-center gap-2 text-slate-500 text-sm py-2">
                            <div className="flex gap-1">
                              <span className="typing-dot w-1.5 h-1.5 bg-purple-500 rounded-full" />
                              <span className="typing-dot w-1.5 h-1.5 bg-purple-500 rounded-full" />
                              <span className="typing-dot w-1.5 h-1.5 bg-purple-500 rounded-full" />
                            </div>
                            <span>Analyzing your request...</span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Summary / Final Response */}
            {message.content && (
              <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
                <div className="px-4 py-2.5 bg-gradient-to-r from-teal-50 to-emerald-50 border-b border-slate-200 flex items-center gap-2">
                  <div className="w-2 h-2 bg-teal-500 rounded-full" />
                  <span className="text-sm font-semibold text-teal-700">Summary</span>
                </div>
                <div className="p-5">
                  <div className="prose prose-slate max-w-none markdown-content">
                    <ReactMarkdown
                      remarkPlugins={[remarkMath, remarkGfm]}
                      rehypePlugins={[rehypeKatex]}
                      components={{
                        code({ className, children, ...props }) {
                          const match = /language-(\w+)/.exec(className || '');
                          const codeString = String(children).replace(/\n$/, '');
                          const inline = !match && !codeString.includes('\n');
                          
                          if (inline) {
                            return (
                              <code className="px-1.5 py-0.5 bg-slate-100 text-slate-800 rounded text-sm font-mono" {...props}>
                                {children}
                              </code>
                            );
                          }
                          
                          return (
                            <div className="my-4 rounded-lg overflow-hidden not-prose">
                              {match && (
                                <div className="bg-slate-800 px-4 py-2 text-xs text-slate-400 border-b border-slate-700 flex items-center justify-between">
                                  <span>{match[1]}</span>
                                  <button 
                                    onClick={() => navigator.clipboard.writeText(codeString)}
                                    className="text-slate-500 hover:text-slate-300 transition-colors"
                                  >
                                    Copy
                                  </button>
                                </div>
                              )}
                              <SyntaxHighlighter
                                style={oneDark}
                                language={match?.[1] || 'text'}
                                PreTag="div"
                                customStyle={{
                                  margin: 0,
                                  borderRadius: match ? '0 0 8px 8px' : '8px',
                                  fontSize: '13px',
                                  lineHeight: '1.6',
                                }}
                              >
                                {codeString}
                              </SyntaxHighlighter>
                            </div>
                          );
                        },
                        p: ({ children }) => <p className="mb-4 last:mb-0 leading-7 text-slate-700">{children}</p>,
                        h1: ({ children }) => <h1 className="text-2xl font-bold text-slate-800 mt-6 mb-4 pb-2 border-b border-slate-200">{children}</h1>,
                        h2: ({ children }) => <h2 className="text-xl font-bold text-slate-800 mt-6 mb-3">{children}</h2>,
                        h3: ({ children }) => <h3 className="text-lg font-semibold text-slate-800 mt-5 mb-2">{children}</h3>,
                        h4: ({ children }) => <h4 className="text-base font-semibold text-slate-700 mt-4 mb-2">{children}</h4>,
                        ul: ({ children }) => <ul className="list-disc ml-6 mb-4 space-y-2">{children}</ul>,
                        ol: ({ children }) => <ol className="list-decimal ml-6 mb-4 space-y-2">{children}</ol>,
                        li: ({ children }) => <li className="text-slate-700 leading-7 pl-1">{children}</li>,
                        strong: ({ children }) => <strong className="font-bold text-slate-900">{children}</strong>,
                        em: ({ children }) => <em className="italic text-slate-600">{children}</em>,
                        blockquote: ({ children }) => (
                          <blockquote className="border-l-4 border-teal-500 pl-4 my-4 py-2 bg-teal-50/50 rounded-r-lg text-slate-600 italic">
                            {children}
                          </blockquote>
                        ),
                        a: ({ href, children }) => (
                          <a 
                            href={href} 
                            className="text-teal-600 hover:text-teal-700 underline decoration-teal-300 hover:decoration-teal-500 transition-colors" 
                            target="_blank" 
                            rel="noopener noreferrer"
                          >
                            {children}
                          </a>
                        ),
                        hr: () => <hr className="my-6 border-slate-200" />,
                        // Enhanced table styling
                        table: ({ children }) => (
                          <div className="overflow-x-auto my-6 rounded-lg border border-slate-200 shadow-sm">
                            <table className="min-w-full divide-y divide-slate-200">
                              {children}
                            </table>
                          </div>
                        ),
                        thead: ({ children }) => <thead className="bg-slate-50">{children}</thead>,
                        tbody: ({ children }) => <tbody className="bg-white divide-y divide-slate-100">{children}</tbody>,
                        tr: ({ children }) => <tr className="hover:bg-slate-50 transition-colors">{children}</tr>,
                        th: ({ children }) => (
                          <th className="px-4 py-3 text-left text-xs font-semibold text-slate-600 uppercase tracking-wider">
                            {children}
                          </th>
                        ),
                        td: ({ children }) => (
                          <td className="px-4 py-3 text-sm text-slate-700 whitespace-nowrap">
                            {children}
                          </td>
                        ),
                        // Image handling
                        img: ({ src, alt }) => (
                          <img 
                            src={src} 
                            alt={alt || ''} 
                            className="rounded-lg max-w-full h-auto my-4 shadow-md"
                          />
                        ),
                      }}
                    >
                      {processedContent}
                    </ReactMarkdown>

                    {/* Streaming indicator */}
                    {isStreaming && (
                      <span className="inline-flex gap-1 ml-1">
                        <span className="typing-dot w-1.5 h-1.5 bg-teal-500 rounded-full" />
                        <span className="typing-dot w-1.5 h-1.5 bg-teal-500 rounded-full" />
                        <span className="typing-dot w-1.5 h-1.5 bg-teal-500 rounded-full" />
                      </span>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Loading state */}
            {isStreaming && !message.content && thinkingSteps.length === 0 && (
              <div className="bg-white border border-slate-200 rounded-xl p-6">
                <div className="flex items-center gap-3 text-slate-500">
                  <div className="flex gap-1">
                    <span className="typing-dot w-2 h-2 bg-teal-500 rounded-full" />
                    <span className="typing-dot w-2 h-2 bg-teal-500 rounded-full" />
                    <span className="typing-dot w-2 h-2 bg-teal-500 rounded-full" />
                  </div>
                  <span>Processing your request...</span>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function ThinkingStepDisplay({ step }: { step: ThinkingStep }) {
  const getIcon = () => {
    if (step.type === 'tool') {
      const name = step.toolName?.toLowerCase() || step.content.toLowerCase();
      if (name.includes('search')) return <Search size={14} className="text-blue-500" />;
      if (name.includes('code') || name.includes('python') || name.includes('sandbox')) return <Code size={14} className="text-green-500" />;
      if (name.includes('scrape') || name.includes('web')) return <Globe size={14} className="text-purple-500" />;
      return <Zap size={14} className="text-amber-500" />;
    }
    if (step.type === 'result') return <CheckCircle2 size={14} className="text-green-500" />;
    return <Brain size={14} className="text-purple-500" />;
  };

  // For thinking type, don't show a label - just the content
  // For tools and results, show what's happening
  const showLabel = step.type !== 'thinking';

  return (
    <div className="flex gap-3">
      <div className={clsx(
        "w-6 h-6 rounded-lg flex items-center justify-center shrink-0 mt-0.5",
        step.type === 'thinking' ? 'bg-purple-50' : 'bg-slate-100'
      )}>
        {getIcon()}
      </div>
      <div className="flex-1 min-w-0">
        {showLabel && (
          <p className="text-xs font-medium text-slate-500 mb-1">
            {step.type === 'tool' ? 'Action' : 'Output'}
          </p>
        )}
        <p className={clsx(
          "text-sm leading-relaxed whitespace-pre-wrap",
          step.type === 'thinking' ? 'text-slate-600 italic' : 'text-slate-700'
        )}>
          {step.content}
        </p>
      </div>
    </div>
  );
}

function parseThinkingLine(line: string): ThinkingStep {
  const trimmed = line.trim();
  
  // Check for tool usage patterns
  if (trimmed.startsWith('Using tool:')) {
    const toolName = trimmed.replace('Using tool:', '').trim();
    return { type: 'tool', content: `Executing ${formatToolName(toolName)}...`, toolName };
  }
  
  if (trimmed.startsWith('Result from')) {
    return { type: 'result', content: trimmed.replace(/^Result from \w+:/, '').trim() };
  }
  
  if (trimmed.startsWith('Running Python code:') || trimmed.startsWith('Searching for:')) {
    return { type: 'tool', content: trimmed, toolName: trimmed.split(':')[0] };
  }
  
  if (trimmed.startsWith('Code output:') || trimmed.startsWith('Result:')) {
    return { type: 'result', content: trimmed };
  }
  
  // Generic thinking
  return { type: 'thinking', content: trimmed };
}

// Merge consecutive thinking steps into one for cleaner display
function mergeConsecutiveThinking(steps: ThinkingStep[]): ThinkingStep[] {
  if (steps.length === 0) return [];
  
  const merged: ThinkingStep[] = [];
  let currentThinking: string[] = [];
  
  for (const step of steps) {
    if (step.type === 'thinking') {
      currentThinking.push(step.content);
    } else {
      // Flush accumulated thinking
      if (currentThinking.length > 0) {
        merged.push({
          type: 'thinking',
          content: currentThinking.join('\n\n'),
        });
        currentThinking = [];
      }
      merged.push(step);
    }
  }
  
  // Flush remaining thinking
  if (currentThinking.length > 0) {
    merged.push({
      type: 'thinking',
      content: currentThinking.join('\n\n'),
    });
  }
  
  return merged;
}

function formatToolName(name: string): string {
  return name
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .replace('Create Sandbox', 'Code Sandbox')
    .replace('Run Python Code', 'Python Execution');
}

function preprocessMathContent(text: string): string {
  if (!text) return '';
  
  let result = text;
  
  // Convert \boxed{} to bold (non-math usage)
  result = result.replace(/\\boxed\{([^}]+)\}/g, '**$1**');
  
  // Convert common LaTeX commands that might appear outside math mode
  result = result.replace(/\\times(?![a-zA-Z])/g, '×');
  result = result.replace(/\\approx(?![a-zA-Z])/g, '≈');
  result = result.replace(/\\cdot(?![a-zA-Z])/g, '·');
  result = result.replace(/\\pm(?![a-zA-Z])/g, '±');
  result = result.replace(/\\neq(?![a-zA-Z])/g, '≠');
  result = result.replace(/\\leq(?![a-zA-Z])/g, '≤');
  result = result.replace(/\\geq(?![a-zA-Z])/g, '≥');
  result = result.replace(/\\infty(?![a-zA-Z])/g, '∞');
  result = result.replace(/\\pi(?![a-zA-Z])/g, 'π');
  result = result.replace(/\\alpha(?![a-zA-Z])/g, 'α');
  result = result.replace(/\\beta(?![a-zA-Z])/g, 'β');
  result = result.replace(/\\gamma(?![a-zA-Z])/g, 'γ');
  result = result.replace(/\\delta(?![a-zA-Z])/g, 'δ');
  result = result.replace(/\\theta(?![a-zA-Z])/g, 'θ');
  result = result.replace(/\\lambda(?![a-zA-Z])/g, 'λ');
  result = result.replace(/\\mu(?![a-zA-Z])/g, 'μ');
  result = result.replace(/\\sigma(?![a-zA-Z])/g, 'σ');
  result = result.replace(/\\omega(?![a-zA-Z])/g, 'ω');
  result = result.replace(/\\sum(?![a-zA-Z])/g, '∑');
  result = result.replace(/\\prod(?![a-zA-Z])/g, '∏');
  result = result.replace(/\\int(?![a-zA-Z])/g, '∫');
  result = result.replace(/\\sqrt\{([^}]+)\}/g, '√($1)');
  
  // Convert simple exponents like 10^6 or 2^{10} to proper format for KaTeX
  // Only if not already in math mode ($..$ or $$..$$)
  result = result.replace(/(?<!\$)(\d+)\^(\d+)(?!\$)/g, '$$$1^{$2}$$');
  result = result.replace(/(?<!\$)(\d+)\^\{(\d+[\d,]*)\}(?!\$)/g, '$$$1^{$2}$$');
  
  // Convert scientific notation like 9.8 × 10^{602,059} to proper math
  result = result.replace(/(\d+\.?\d*)\s*×\s*10\^{?(\d+[\d,]*)}?/g, '$$$1 \\times 10^{$2}$$');
  
  return result;
}
