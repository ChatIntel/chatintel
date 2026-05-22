import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiRequest, setToken, clearToken } from '@/lib/api/client';
import type { User, TokenResponse } from '@/lib/api/types';

interface AuthContextType {
  user: User | null;
  loading: boolean;
  signUp: (email: string, password: string, fullName?: string) => Promise<{ error: string | null }>;
  signIn: (email: string, password: string) => Promise<{ error: string | null }>;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('chatintel_token');
    if (!token) {
      setLoading(false);
      return;
    }
    apiRequest<User>('/auth/me')
      .then(setUser)
      .catch(() => clearToken())
      .finally(() => setLoading(false));
  }, []);

  const signUp = async (email: string, password: string, fullName = '') => {
    try {
      const res = await apiRequest<TokenResponse>('/auth/signup', {
        method: 'POST',
        body: JSON.stringify({ email, password, full_name: fullName }),
        auth: false,
      });
      setToken(res.access_token);
      const me = await apiRequest<User>('/auth/me');
      setUser(me);
      return { error: null };
    } catch (e: any) {
      return { error: e.message };
    }
  };

  const signIn = async (email: string, password: string) => {
    try {
      const res = await apiRequest<TokenResponse>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
        auth: false,
      });
      setToken(res.access_token);
      const me = await apiRequest<User>('/auth/me');
      setUser(me);
      return { error: null };
    } catch (e: any) {
      return { error: e.message };
    }
  };

  const signOut = () => {
    clearToken();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, signUp, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
};
