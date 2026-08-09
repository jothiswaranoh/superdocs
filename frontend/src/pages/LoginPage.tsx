import * as React from 'react';
import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Sparkles, Mail, Lock, LogIn, Loader2, KeyRound } from 'lucide-react';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { useAuth } from '../context/AuthContext';

export function LoginPage() {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [email, setEmail] = useState('admin@superdocs.app');
  const [password, setPassword] = useState('admin123');
  const [isLoading, setIsLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) return;

    setIsLoading(true);
    setErrorMsg(null);

    try {
      await login({ email, password });
      navigate('/');
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || err.message || 'Login failed.');
    } finally {
      setIsLoading(false);
    }
  };

  const setDemoCredentials = (role: 'admin' | 'user') => {
    if (role === 'admin') {
      setEmail('admin@superdocs.app');
      setPassword('admin123');
    } else {
      setEmail('user@superdocs.app');
      setPassword('user123');
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-slate-950 text-foreground font-sans relative overflow-hidden">
      {/* Background Glow */}
      <div className="absolute -top-40 -left-40 w-96 h-96 rounded-full bg-indigo-600/20 blur-3xl pointer-events-none" />
      <div className="absolute -bottom-40 -right-40 w-96 h-96 rounded-full bg-purple-600/20 blur-3xl pointer-events-none" />

      <Card className="w-full max-w-md glass-panel relative z-10 border border-slate-800 shadow-2xl">
        <CardHeader className="text-center pb-2">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center mx-auto mb-3 shadow-lg shadow-indigo-500/20">
            <Sparkles className="w-6 h-6 text-white" />
          </div>
          <CardTitle className="text-2xl font-bold text-white font-heading">
            Sign In to SuperDocs
          </CardTitle>
          <CardDescription className="text-xs text-slate-400 mt-1">
            SuperDocs API Source of Truth Authentication
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-4 pt-4">
          {errorMsg && (
            <div className="p-3 rounded-xl bg-rose-950/40 border border-rose-500/40 text-rose-300 text-xs text-center font-medium animate-in fade-in duration-200">
              {errorMsg}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Email Address</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
                <Input
                  type="email"
                  placeholder="name@superdocs.app"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="pl-9 text-xs"
                  required
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
                <Input
                  type="password"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="pl-9 text-xs"
                  required
                />
              </div>
            </div>

            <Button
              type="submit"
              variant="gradient"
              size="md"
              disabled={isLoading}
              className="w-full mt-2 from-indigo-600 to-purple-600 shadow-lg shadow-indigo-500/20"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin mr-1" /> Signing In...
                </>
              ) : (
                <>
                  <LogIn className="w-4 h-4 mr-1" /> Sign In
                </>
              )}
            </Button>
          </form>

          {/* Quick Demo Credentials helper */}
          <div className="pt-3 border-t border-slate-800/80">
            <p className="text-[11px] font-semibold text-slate-500 text-center uppercase tracking-wider mb-2 flex items-center justify-center gap-1">
              <KeyRound className="w-3 h-3 text-indigo-400" /> Demo Credentials:
            </p>
            <div className="flex items-center justify-center gap-2">
              <button
                type="button"
                onClick={() => setDemoCredentials('admin')}
                className="px-2.5 py-1 rounded-lg bg-purple-950/40 border border-purple-800/40 text-[11px] font-medium text-purple-300 hover:bg-purple-900/40 transition-colors"
              >
                Admin (admin@superdocs.app)
              </button>
              <button
                type="button"
                onClick={() => setDemoCredentials('user')}
                className="px-2.5 py-1 rounded-lg bg-indigo-950/40 border border-indigo-800/40 text-[11px] font-medium text-indigo-300 hover:bg-indigo-900/40 transition-colors"
              >
                User (user@superdocs.app)
              </button>
            </div>
          </div>
        </CardContent>

        <CardFooter className="justify-center border-t border-slate-800/80 pt-4 pb-6">
          <p className="text-xs text-slate-400">
            Don't have an account?{' '}
            <Link to="/signup" className="text-indigo-400 font-semibold hover:underline">
              Create Account
            </Link>
          </p>
        </CardFooter>
      </Card>
    </div>
  );
}
