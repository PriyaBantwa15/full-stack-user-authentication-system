import { apiRequest } from "@/lib/api-client";
import type {
  AuthTokenResponse,
  MessageResponse,
  User,
  UserListResponse,
} from "@/types/auth";

export const authService = {
  register(payload: { name: string; email: string; password: string }): Promise<User> {
    return apiRequest<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthRefresh: true,
    });
  },

  login(payload: { email: string; password: string }): Promise<AuthTokenResponse> {
    return apiRequest<AuthTokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthRefresh: true,
    });
  },

  logout(): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/auth/logout", {
      method: "POST",
      skipAuthRefresh: true,
    });
  },

  getMe(): Promise<User> {
    return apiRequest<User>("/auth/me", {
      method: "GET",
    });
  },

  verifyEmail(token: string): Promise<User> {
    return apiRequest<User>("/auth/verify-email", {
      method: "POST",
      body: JSON.stringify({ token }),
      skipAuthRefresh: true,
    });
  },

  resendVerification(): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/auth/resend-verification", {
      method: "POST",
    });
  },

  forgotPassword(email: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
      skipAuthRefresh: true,
    });
  },

  resetPassword(payload: { token: string; new_password: string }): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthRefresh: true,
    });
  },

  getVerifiedWorkspace(): Promise<MessageResponse> {
    return apiRequest<MessageResponse>("/users/verified-workspace", {
      method: "GET",
    });
  },

  listUsers(): Promise<UserListResponse> {
    return apiRequest<UserListResponse>("/users", {
      method: "GET",
    });
  },
};
