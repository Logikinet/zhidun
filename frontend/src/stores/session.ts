import { defineStore } from "pinia";
import { getMe, type AuthUser } from "@/api/auth";

const TOKEN_KEY = "zsd_token";
const USER_KEY = "zsd_user";

export const useSessionStore = defineStore("session", {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || "",
    user: (JSON.parse(localStorage.getItem(USER_KEY) || "null") as AuthUser | null) || null,
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.token),
  },
  actions: {
    setSession(token: string, user: AuthUser) {
      this.token = token;
      this.user = user;
      localStorage.setItem(TOKEN_KEY, token);
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    },
    clearSession() {
      this.token = "";
      this.user = null;
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    },
    async refreshMe() {
      if (!this.token) {
        return null;
      }
      const user = await getMe();
      this.user = user;
      localStorage.setItem(USER_KEY, JSON.stringify(user));
      return user;
    },
  },
});
