'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useStore } from '@/lib/store';
import { authApi } from '@/lib/api';

export default function Home() {
  const router = useRouter();
  const { setUser, isAuthenticated } = useStore();

  useEffect(() => {
    const checkAuth = async () => {
      const token = localStorage.getItem('accessToken');
      
      if (token) {
        try {
          const user = await authApi.me(token);
          setUser(user, token);
          router.push('/chat');
        } catch {
          localStorage.removeItem('accessToken');
          localStorage.removeItem('refreshToken');
          router.push('/login');
        }
      } else {
        router.push('/login');
      }
    };

    if (!isAuthenticated) {
      checkAuth();
    } else {
      router.push('/chat');
    }
  }, [isAuthenticated, router, setUser]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-surface-50 to-surface-100">
      <div className="text-center">
        <h1 className="text-3xl font-bold text-primary-600">Reasonflow</h1>
        <p className="text-surface-500 mt-2">Loading...</p>
      </div>
    </div>
  );
}

