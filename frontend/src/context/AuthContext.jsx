import {
  createContext,
  useContext,
  useState,
  useEffect
} from "react";

import {
  login as loginAPI,
  signup as signupAPI
} from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {

  const [token, setToken] = useState(
    localStorage.getItem("twiggy_token")
  );

  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(
        localStorage.getItem("twiggy_user")
      );
    } catch {
      return null;
    }
  });

  const saveAuth = (data) => {
    localStorage.setItem("twiggy_token", data.token);

    localStorage.setItem(
      "twiggy_user",
      JSON.stringify(data.user)
    );

    setToken(data.token);
    setUser(data.user);
  };

  const login = async (credentials) => {
    const data = await loginAPI(credentials);
    saveAuth(data);
    return data;
  };

  const signup = async (userData) => {
    const data = await signupAPI(userData);
    saveAuth(data);
    return data;
  };

  const logout = () => {
    localStorage.removeItem("twiggy_token");
    localStorage.removeItem("twiggy_user");

    setToken(null);
    setUser(null);
  };

  const updateUser = (updatedUser) => {
    localStorage.setItem(
      "twiggy_user",
      JSON.stringify(updatedUser)
    );

    setUser(updatedUser);
  };

  useEffect(() => {
    window.addEventListener(
      "twiggy:unauthorized",
      logout
    );

    return () => {
      window.removeEventListener(
        "twiggy:unauthorized",
        logout
      );
    };
  }, []);

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        isAuthenticated: Boolean(token && user),
        login,
        signup,
        logout,
        updateUser
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}