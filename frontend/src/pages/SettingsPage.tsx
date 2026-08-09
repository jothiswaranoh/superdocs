import * as React from 'react';
import { useState } from 'react';
import { Settings, Key, Server, Folder, Save, CheckCircle2, Cpu } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';

export function SettingsPage() {
  const [saved, setSaved] = useState(false);
  const [form, setForm] = useState({
    openaiKey: 'sk-proj-••••••••••••••••••••••••',
    superdocsKey: 'sd_live_••••••••••••••••••••',
    superdocsUrl: 'https://api.superdocs.ai',
    mcpUrl: 'http://localhost:8001',
    uploadDir: 'uploads',
    aiModel: 'gpt-4o-mini',
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Title */}
      <div>
        <h1 className="text-2xl font-bold text-white font-heading">Settings & Credentials</h1>
        <p className="text-sm text-slate-400">
          Configure API connection endpoints, SuperDocs base URL, and MCP server parameters.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* API Credentials */}
        <Card className="glass-panel">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Key className="w-5 h-5 text-indigo-400" />
              <CardTitle className="text-base">API Credentials</CardTitle>
            </div>
            <CardDescription>Target API keys stored securely in backend .env configuration</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">OPENAI_API_KEY</label>
              <Input
                type="password"
                value={form.openaiKey}
                onChange={(e) => setForm({ ...form, openaiKey: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">SUPERDOCS_API_KEY</label>
              <Input
                type="password"
                value={form.superdocsKey}
                onChange={(e) => setForm({ ...form, superdocsKey: e.target.value })}
              />
            </div>
          </CardContent>
        </Card>

        {/* Server & Service Endpoints */}
        <Card className="glass-panel">
          <CardHeader>
            <div className="flex items-center gap-2">
              <Server className="w-5 h-5 text-purple-400" />
              <CardTitle className="text-base">Service Endpoints</CardTitle>
            </div>
            <CardDescription>Network configurations for remote and local microservices</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">SUPERDOCS_BASE_URL</label>
                <Input
                  type="text"
                  value={form.superdocsUrl}
                  onChange={(e) => setForm({ ...form, superdocsUrl: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1.5">MCP_SERVER_URL</label>
                <Input
                  type="text"
                  value={form.mcpUrl}
                  onChange={(e) => setForm({ ...form, mcpUrl: e.target.value })}
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">UPLOAD_DIRECTORY</label>
              <Input
                type="text"
                value={form.uploadDir}
                onChange={(e) => setForm({ ...form, uploadDir: e.target.value })}
              />
            </div>
          </CardContent>
          <CardFooter className="flex items-center justify-between">
            {saved ? (
              <span className="text-xs text-emerald-400 flex items-center gap-1.5 font-medium">
                <CheckCircle2 className="w-4 h-4" /> Configuration saved successfully
              </span>
            ) : (
              <span className="text-xs text-slate-500">Changes update local configuration state</span>
            )}
            <Button type="submit" variant="gradient" size="sm">
              <Save className="w-4 h-4" /> Save Settings
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}
