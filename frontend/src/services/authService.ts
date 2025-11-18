import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface UserResponse {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  organization_id: number;
  team_id: number | null;
  role: string;
  access_token: string;
  refresh_token: string | null;
  token_type: string;
}

export interface RegisterData {
  email: string;
  password: string;
  full_name: string;
  organization_name: string;
  organization_slug?: string;
}

class AuthService {
  async login(email: string, password: string): Promise<UserResponse> {
    const response = await axios.post(`${API_URL}/api/v1/auth/login`, {
      email,
      password,
    });
    return response.data;
  }

  async register(data: RegisterData): Promise<UserResponse> {
    const response = await axios.post(`${API_URL}/api/v1/auth/register`, data);
    return response.data;
  }

  async refreshToken(refreshToken: string): Promise<{ access_token: string }> {
    const response = await axios.post(`${API_URL}/api/v1/auth/refresh`, {
      refresh_token: refreshToken,
    });
    return response.data;
  }

  async getCurrentUser(token: string): Promise<UserResponse> {
    const response = await axios.get(`${API_URL}/api/v1/auth/me`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  }

  async logout(token: string): Promise<void> {
    await axios.post(
      `${API_URL}/api/v1/auth/logout`,
      {},
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );
  }
}

export const authService = new AuthService();
