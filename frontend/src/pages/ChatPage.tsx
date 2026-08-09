import * as React from 'react';
import { useState, useRef, useEffect } from 'react';
import {
  MessageSquare,
  Send,
  Trash2,
  Copy,
  Check,
  Bot,
  User,
  Sparkles,
  Loader2,
  Database,
  HelpCircle,
} from 'lucide-react';
import { Card, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { useChat, useClearChat } from '../hooks/useChat';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export function ChatPage() {
  const chatMutation = useChat();
  const clearChatMutation = useClearChat();

  const [inputMessage, setInputMessage] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'msg-welcome',
      role: 'assistant',
      content:
        'Hello! I am SuperDocs AI. Ask me any question about your uploaded project documents, architecture, decisions, action items, or technologies.',
      timestamp: new Date().toISOString(),
    },
  ]);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, chatMutation.isPending]);

  // Suggested Prompt Chips
  const suggestedPrompts = [
    'What decisions were made?',
    'What are the pending action items?',
    'Which documents discuss Docker?',
    'Summarize the architecture.',
    'What risks exist?',
    'Which tasks are assigned to Alice?',
    'Which documents mention authentication?',
  ];

  const handleSendMessage = async (textToSend?: string) => {
    const text = textToSend || inputMessage;
    if (!text || !text.trim()) return;

    const userMsg: Message = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: text.trim(),
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!textToSend) setInputMessage('');

    try {
      const res = await chatMutation.mutateAsync(text.trim());
      const assistantMsg: Message = {
        id: res.message.id,
        role: 'assistant',
        content: res.message.content,
        timestamp: res.message.timestamp,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      const errorMsg: Message = {
        id: `err-${Date.now()}`,
        role: 'assistant',
        content: 'Apologies, I encountered an error querying SuperDocs AI: ' + (err.message || err),
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMsg]);
    }
  };

  const handleClearConversation = async () => {
    if (!window.confirm('Clear conversation history and start a new SuperDocs session?')) return;

    try {
      await clearChatMutation.mutateAsync();
      setMessages([
        {
          id: `msg-welcome-${Date.now()}`,
          role: 'assistant',
          content:
            'Conversation reset. I am SuperDocs AI. How can I assist you with your project documents?',
          timestamp: new Date().toISOString(),
        },
      ]);
    } catch (err: any) {
      alert('Failed to clear conversation: ' + (err.message || err));
    }
  };

  const handleCopyMessage = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2500);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-6.5rem)] max-w-5xl mx-auto space-y-4">
      {/* Top Header */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-800 flex-shrink-0">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white font-heading">AI Project Chat</h1>
            <Badge variant="purple" className="flex items-center gap-1 text-[11px] font-mono">
              <Database className="w-3 h-3 text-purple-300" /> Session: sd-session-project-chat
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-0.5">
            Query all uploaded project documents via SuperDocs AI session (<code className="text-purple-300 font-mono">POST /v1/chat</code>).
          </p>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={handleClearConversation}
          disabled={clearChatMutation.isPending}
          className="border-rose-500/40 text-rose-300 hover:bg-rose-950/40"
        >
          <Trash2 className="w-3.5 h-3.5 mr-1" /> Clear Conversation
        </Button>
      </div>

      {/* Suggested Prompt Chips Carousel */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none flex-shrink-0">
        <span className="text-[11px] uppercase font-bold text-slate-500 flex items-center gap-1 flex-shrink-0">
          <HelpCircle className="w-3.5 h-3.5 text-indigo-400" /> Prompts:
        </span>
        {suggestedPrompts.map((prompt, idx) => (
          <button
            key={idx}
            onClick={() => handleSendMessage(prompt)}
            disabled={chatMutation.isPending}
            className="px-3 py-1.5 rounded-full bg-slate-900/90 border border-slate-800 text-xs text-slate-300 hover:text-white hover:border-indigo-500/50 hover:bg-indigo-950/30 transition-all flex-shrink-0 font-medium"
          >
            {prompt}
          </button>
        ))}
      </div>

      {/* Main Chat Conversation Messages Feed */}
      <div className="flex-1 overflow-y-auto space-y-4 p-4 rounded-2xl bg-slate-950/80 border border-slate-800 glass-panel">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex items-start gap-3 animate-in fade-in duration-200 ${
              msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'
            }`}
          >
            {/* Avatar Icon */}
            <div
              className={`w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 shadow-md ${
                msg.role === 'user'
                  ? 'bg-gradient-to-tr from-indigo-600 to-purple-600 text-white'
                  : 'bg-slate-900 border border-purple-500/40 text-purple-300'
              }`}
            >
              {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            {/* Message Bubble Card */}
            <div
              className={`max-w-[82%] rounded-2xl p-4 space-y-1.5 relative group ${
                msg.role === 'user'
                  ? 'bg-indigo-600/20 border border-indigo-500/40 text-white rounded-tr-xs'
                  : 'bg-slate-900/90 border border-slate-800 text-slate-200 rounded-tl-xs'
              }`}
            >
              <div className="flex items-center justify-between gap-4 mb-1">
                <span className="text-[11px] font-bold text-slate-400">
                  {msg.role === 'user' ? 'You' : 'SuperDocs AI'}
                </span>

                {/* Copy Action Button */}
                <button
                  onClick={() => handleCopyMessage(msg.id, msg.content)}
                  className="text-slate-500 hover:text-slate-200 transition-colors opacity-0 group-hover:opacity-100"
                  title="Copy message"
                >
                  {copiedId === msg.id ? (
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                  ) : (
                    <Copy className="w-3.5 h-3.5" />
                  )}
                </button>
              </div>

              <div className="text-xs leading-relaxed font-sans whitespace-pre-wrap">
                {msg.content}
              </div>

              <span className="text-[10px] text-slate-500 block text-right font-mono mt-1">
                {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
          </div>
        ))}

        {/* Loading Animated Indicator */}
        {chatMutation.isPending && (
          <div className="flex items-start gap-3 animate-in fade-in duration-200">
            <div className="w-8 h-8 rounded-xl bg-slate-900 border border-purple-500/40 text-purple-300 flex items-center justify-center shadow-md">
              <Bot className="w-4 h-4" />
            </div>
            <div className="bg-slate-900/90 border border-slate-800 text-slate-300 rounded-2xl p-4 rounded-tl-xs flex items-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin text-purple-400" />
              <span className="text-xs font-medium">SuperDocs AI is thinking...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Box Controls */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSendMessage();
        }}
        className="flex items-center gap-3 flex-shrink-0"
      >
        <div className="relative flex-1">
          <Input
            type="text"
            placeholder="Ask SuperDocs AI any question about your documents, tasks, architecture..."
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            disabled={chatMutation.isPending}
            className="pr-12 text-sm"
          />
        </div>

        <Button
          type="submit"
          variant="gradient"
          size="md"
          disabled={chatMutation.isPending || !inputMessage.trim()}
          className="shadow-lg shadow-indigo-500/20"
        >
          {chatMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <>
              <Send className="w-4 h-4" /> Send
            </>
          )}
        </Button>
      </form>
    </div>
  );
}
