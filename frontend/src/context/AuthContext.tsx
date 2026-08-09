import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { UserProfile, LoginRequest, SignupRequest } from '../types';
import { apiService, apiClient } from '../services/api';

interface AuthContextType {
  user: UserProfile | null;
  token: string | null;
  isAuthenticated: boolean;
  isAdmin: boolean;
  isLoading: boolean;
  login: (credentials: LoginRequest) => Promise<void>;
  signup: (details: SignupRequest) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('superdocs_auth_token'));
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Initialize session from stored token
  useEffect(() => {
    async function initAuth() {
      const storedToken = localStorage.getItem('superdocs_auth_token');
      if (storedToken) {
        try {
          const profile = await apiService.getMe();
          setUser(profile);
          setToken(storedToken);
        } catch (err) {
          console.warn('[AuthContext] Session expired or token invalid. Clearing session.');
          localStorage.removeItem('superdocs_auth_token');
          setToken(null);
          setUser(null);
        }
      }
      setIsLoading(false);
    }

    initAuth();
  }, []);

  // Axios response interceptor for 401 unauthorized handling
  useEffect(() => {
    const interceptor = apiClient.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response && error.response.status === 401) {
          console.warn('[AuthContext] 401 Unauthorized encountered. Logging out user.');
          localStorage.removeItem('superdocs_auth_token');
          setToken(null);
          setUser(null);
          if (window.location.pathname !== '/login' && window.location.pathname !== '/signup') {
            window.location.href = '/login';
          }
        }
        return Promise.reject(error);
      }
    );

    return () => {
      apiClient.interceptors.response.eject(interceptor);
    };
  }, []);

  const login = async (credentials: LoginRequest) => {
    const res = await apiService.login(credentials);
    localStorage.setItem('superdocs_auth_token', res.access_token);
    setToken(res.access_token);
    setUser(res.user);
  };

  const signup = async (details: SignupRequest) => {
    const res = await apiService.signup(details);
    localStorage.setItem('superdocs_auth_token', res.access_token);
    setToken(res.access_token);
    setUser(res.user);
  };

  const logout = async () => {
    try {
      await apiService.logout();
    } catch (e) {
      // Ignore network errors on logout
    } finally {
      localStorage.removeItem('superdocs_auth_token');
      setToken(null);
      setUser(null);
      window.location.href = '/login';
    }
  };

  const value: AuthContextType = {
    user,
    token,
    isAuthenticated: !!user && !!token,
    isAdmin: user?.role === 'admin',
    isLoading,
    login,
    signup,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
