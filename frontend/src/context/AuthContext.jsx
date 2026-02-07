import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { loginUser, getCurrentUser, logoutUser } from '@/lib/api';

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem('sirp_token'));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Check if user is authenticated on mount
  useEffect(() => {
    const initAuth = async () => {
      const savedToken = localStorage.getItem('sirp_token');
      if (savedToken) {
        try {
          const response = await getCurrentUser();
          setUser(response.data);
          setToken(savedToken);
        } catch (err) {
          // Token expired or invalid
          localStorage.removeItem('sirp_token');
          setToken(null);
          setUser(null);
        }
      }
      setLoading(false);
    };
    initAuth();
  }, []);

  const login = useCallback(async (email, password) => {
    setError(null);
    setLoading(true);
    try {
      const response = await loginUser({ email, password });
      const { access_token, user: userData } = response.data;
      
      localStorage.setItem('sirp_token', access_token);
      setToken(access_token);
      setUser(userData);
      setLoading(false);
      return { success: true };
    } catch (err) {
      const errorMessage = err.response?.data?.detail || 'Error al iniciar sesión';
      setError(errorMessage);
      setLoading(false);
      return { success: false, error: errorMessage };
    }
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('sirp_token');
    setToken(null);
    setUser(null);
    logoutUser();
  }, []);

  const isAdmin = user?.role === 'admin';
  const isValidator = user?.role === 'validator';
  const isAuthenticated = !!token && !!user;

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        error,
        login,
        logout,
        isAuthenticated,
        isAdmin,
        isValidator,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export default AuthContext;
