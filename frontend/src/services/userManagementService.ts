import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface User {
  id: number;
  email: string;
  full_name: string;
  mobile_number?: string;
  role: string;
  is_active: boolean;
  organization_id: number;
  created_at: string;
}

export interface CreateAdminRequest {
  email: string;
  password: string;
  full_name: string;
  organization_id: number;
}

export interface CreateUserRequest {
  email: string;
  password: string;
  full_name: string;
  mobile_number?: string;
}

export interface UsersListResponse {
  total: number;
  users: User[];
}

class UserManagementService {
  async createAdmin(token: string, data: CreateAdminRequest): Promise<User> {
    const response = await axios.post(`${API_URL}/api/v1/users/create-admin`, data, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  }

  async createUser(token: string, data: CreateUserRequest, organizationId?: number): Promise<User> {
    const headers: any = {
      Authorization: `Bearer ${token}`,
    };

    // Add X-Organization-ID header if organizationId is provided (for super admin)
    if (organizationId) {
      headers['X-Organization-ID'] = organizationId.toString();
    }

    const response = await axios.post(`${API_URL}/api/v1/users/create-user`, data, {
      headers,
    });
    return response.data;
  }

  async bulkUploadUsers(token: string, file: File, organizationId?: number): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);

    const headers: any = {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'multipart/form-data',
    };

    // Add X-Organization-ID header if organizationId is provided (for super admin)
    if (organizationId) {
      headers['X-Organization-ID'] = organizationId.toString();
    }

    const response = await axios.post(`${API_URL}/api/v1/users/bulk-upload`, formData, {
      headers,
    });
    return response.data;
  }

  async listUsers(token: string): Promise<UsersListResponse> {
    const response = await axios.get(`${API_URL}/api/v1/users/list-users`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  }

  async listAdmins(token: string): Promise<UsersListResponse> {
    const response = await axios.get(`${API_URL}/api/v1/users/list-admins`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  }

  async deleteUser(token: string, userId: number): Promise<void> {
    await axios.delete(`${API_URL}/api/v1/users/delete-user/${userId}`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
  }

  async toggleUserStatus(token: string, userId: number): Promise<User> {
    const response = await axios.patch(
      `${API_URL}/api/v1/users/toggle-user-status/${userId}`,
      {},
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );
    return response.data;
  }
}

export const userManagementService = new UserManagementService();
