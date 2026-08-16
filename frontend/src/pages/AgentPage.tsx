import * as React from 'react';
import { useState } from 'react';
import {
  Bot,
  Send,
  Loader2,
  CheckCircle2,
  Terminal,
  Cpu,
  Sparkles,
  Database,
  Code2,
  ChevronDown,
  ChevronUp,
  Layers,
  Wrench,
  HelpCircle,
  Server,
  Network,
} from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { MarkdownRenderer } from '../components/ui/MarkdownRenderer';
import { useToast } from '../components/ui/toast';
import { useAgent } from '../hooks/useAgent';
import { AgentRunResponse } from '../types';

export function AgentPage() {
  const agentMutation = useAgent();
  const { toast } = useToast();
  const [prompt, setPrompt] = useState('Analyze this project and prepare an executive report.');
  const [result, setResult] = useState<AgentRunResponse | null>(null);
  const [showToolDetails, setShowToolDetails] = useState(false);

  const suggestedPrompts = [
    'Analyze this project and prepare an executive report.',
    'Summarize all uploaded documents.',
    'Extract all action items.',
    'Find documents related to Docker.',
    'Which documents discuss authentication?',
    'What decisions were made?',
    'Show project risks.',
    'What are the next steps?',
  ];

  const handleRunAgent = async (promptToSend?: string) => {
    const text = promptToSend || prompt;
    if (!text || !text.trim()) return;

    if (!promptToSend) setPrompt(text);

    try {
      const res = await agentMutation.mutateAsync(text.trim());
      setResult(res);
      toast('Agent Run Completed', 'AI Agent finished processing prompt.', 'success');
    } catch (err: any) {
      toast('AI Agent Execution Failed', err.message || String(err), 'error');
    }
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-16">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-white font-heading">🤖 SuperDocs AI Agent</h1>
            <Badge variant="purple" className="flex items-center gap-1 text-[11px] font-mono">
              <Network className="w-3 h-3 text-purple-300" /> Real SuperDocs MCP Server Protocol
            </Badge>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            Communicates directly with the SuperDocs MCP Server using Model Context Protocol (<code className="text-purple-300 font-mono">tools/list</code>, <code className="text-purple-300 font-mono">tools/call</code>). Zero hardcoded tool dispatchers.
          </p>
        </div>
      </div>

      {/* Suggested Agent Prompts */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none">
        <span className="text-[11px] uppercase font-bold text-slate-500 flex items-center gap-1 flex-shrink-0">
          <HelpCircle className="w-3.5 h-3.5 text-indigo-400" /> Agent Prompts:
        </span>
        {suggestedPrompts.map((p, idx) => (
          <button
            key={idx}
            onClick={() => {
              setPrompt(p);
              handleRunAgent(p);
            }}
            disabled={agentMutation.isPending}
            className="px-3 py-1.5 rounded-full bg-slate-900/90 border border-slate-800 text-xs text-slate-300 hover:text-white hover:border-purple-500/50 hover:bg-purple-950/30 transition-all flex-shrink-0 font-medium"
          >
            {p}
          </button>
        ))}
      </div>

      {/* User Prompt Input Form */}
      <Card className="glass-panel">
        <CardContent className="pt-6">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleRunAgent();
            }}
            className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3"
          >
            <div className="relative flex-1">
              <Input
                type="text"
                placeholder="Instruct SuperDocs AI Agent (e.g. 'Analyze this project and prepare an executive report.')..."
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                disabled={agentMutation.isPending}
                className="text-sm pr-10"
              />
            </div>

            <Button
              type="submit"
              variant="gradient"
              size="md"
              disabled={agentMutation.isPending || !prompt.trim()}
              className="from-purple-600 to-indigo-600 shadow-lg shadow-purple-500/20"
            >
              {agentMutation.isPending ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin mr-1 text-purple-200" /> Executing Plan...
                </>
              ) : (
                <>
                  <Send className="w-4 h-4 text-purple-200 mr-1" /> Run AI Agent
                </>
              )}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Agent Execution Timeline & Status Panel */}
      {(agentMutation.isPending || result) && (
        <div className="space-y-6 animate-in fade-in duration-300">
          <Card className="glass-card border-l-4 border-purple-500">
            <CardHeader className="pb-3 flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-base font-bold text-white flex items-center gap-2">
                  <Server className="w-5 h-5 text-purple-400" /> Real SuperDocs MCP Server Protocol Execution Log
                </CardTitle>
                <CardDescription className="text-xs text-slate-400 mt-0.5">
                  Dynamic tool discovery via <code className="text-purple-300 font-mono">tools/list</code> & execution via <code className="text-purple-300 font-mono">tools/call</code>.
                </CardDescription>
              </div>

              {result && (
                <Badge variant="purple" className="font-mono text-xs">
                  Session: {result.session_id}
                </Badge>
              )}
            </CardHeader>

            <CardContent className="space-y-3">
              {/* Step Logs List */}
              <div className="space-y-2 bg-slate-950/80 p-4 rounded-xl border border-slate-800 font-mono text-xs">
                {agentMutation.isPending ? (
                  <div className="space-y-2">
                    <div className="flex items-center gap-2 text-indigo-400">
                      <Loader2 className="w-4 h-4 animate-spin text-purple-400" />
                      <span>[MCP] Connecting to SuperDocs MCP Server...</span>
                    </div>
                    <div className="flex items-center gap-2 text-slate-500">
                      <span>[MCP] Discovering available tools...</span>
                    </div>
                  </div>
                ) : (
                  result?.logs.map((log) => (
                    <div key={log.step_number} className="flex items-start gap-2.5 text-slate-300">
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0 mt-0.5" />
                      <div>
                        <span className="font-bold text-emerald-300">✓ {log.title}</span>
                        {log.details && <p className="text-[11px] text-slate-400 mt-0.5">{log.details}</p>}
                      </div>
                    </div>
                  ))
                )}
              </div>

              {/* MCP Tool Details Accordion */}
              {result && result.tool_calls.length > 0 && (
                <div className="pt-2">
                  <button
                    onClick={() => setShowToolDetails(!showToolDetails)}
                    className="flex items-center gap-1.5 text-xs text-purple-300 hover:text-purple-200 font-semibold"
                  >
                    <Wrench className="w-3.5 h-3.5" />
                    <span>{showToolDetails ? 'Hide MCP Protocol Execution Details' : 'Show MCP Protocol Execution Details (' + result.tool_calls.length + ' MCP tool calls)'}</span>
                    {showToolDetails ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                  </button>

                  {showToolDetails && (
                    <div className="mt-3 space-y-2 font-mono text-xs bg-slate-950/90 p-3.5 rounded-xl border border-slate-800">
                      {result.tool_calls.map((call, idx) => (
                        <div key={idx} className="p-2.5 rounded bg-slate-900 border border-slate-800 space-y-1">
                          <div className="flex items-center justify-between text-indigo-300 font-bold">
                            <span>[MCP tools/call] {call.tool_name}</span>
                            <Badge variant="purple" className="text-[10px] py-0">{call.status}</Badge>
                          </div>
                          {Object.keys(call.arguments).length > 0 && (
                            <p className="text-[11px] text-slate-400">Payload: {JSON.stringify(call.arguments)}</p>
                          )}
                          <p className="text-[11px] text-slate-300 truncate">MCP Response: {call.result.slice(0, 150)}...</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Final Agent Response Panel with Full Markdown Rendering */}
          {result && (
            <Card className="glass-panel border-l-4 border-emerald-500">
              <CardHeader className="pb-3">
                <CardTitle className="text-lg font-bold text-white flex items-center gap-2">
                  <Bot className="w-5 h-5 text-emerald-400" /> Agent Executive Response Output
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="bg-slate-950/90 p-6 rounded-2xl border border-slate-800">
                  <MarkdownRenderer content={result.final_answer} />
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
