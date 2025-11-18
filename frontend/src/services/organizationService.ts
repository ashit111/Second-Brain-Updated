/**
 * Organization/Instance Management Service
 * API calls for organization management (Super Admin only)
 */
import api from './api';

export interface Organization {
  id: number;
  name: string;
  slug: string;
  email: string | null;
  phone: string | null;
  plan: string;
  is_active: boolean;
  max_users: number;
  max_sops: number;
  created_at: string;
  updated_at: string;
  user_count?: number;
  sop_count?: number;
  admin_name?: string;
  admin_email?: string;
  // Deployment Mode Configuration
  deployment_mode: string; // "online" | "offline"
  rag_provider: string; // "gemini" | "proprietary"
  vector_store_type: string; // "pinecone" | "chromadb"
  llm_provider: string; // "gemini" | "claude" | "ollama"
}

export interface OrganizationCreate {
  name: string;
  admin_name: string;
  admin_email: string;
  admin_password: string;
  email?: string;
  phone?: string;
  plan?: string;
  is_active?: boolean;
  max_users?: number;
  max_sops?: number;
  // Deployment Mode Configuration
  deployment_mode?: string;
  rag_provider?: string;
  vector_store_type?: string;
  llm_provider?: string;
}

export interface OrganizationUpdate {
  name?: string;
  email?: string;
  phone?: string;
  plan?: string;
  is_active?: boolean;
  max_users?: number;
  max_sops?: number;
  // Deployment Mode Configuration
  deployment_mode?: string;
  rag_provider?: string;
  vector_store_type?: string;
  llm_provider?: string;
}

export interface OrganizationListResponse {
  organizations: Organization[];
  total: number;
  skip: number;
  limit: number;
}

export interface DeploymentSettings {
  deployment_mode: string; // "online" | "offline"
  rag_provider: string; // "gemini" | "proprietary"
  vector_store_type: string; // "pinecone" | "chromadb"
  llm_provider: string; // "gemini" | "claude" | "ollama"
}

export interface FeatureAvailability {
  can_create: boolean;
  can_ingest: boolean;
  can_update: boolean; // False for Gemini mode
  can_query: boolean;
  supports_offline: boolean; // True for offline mode
  llm_name: string; // "Gemini 2.5 Flash", "Claude Sonnet 4.5", "Mock LLM (Ollama pending)", etc.
  vector_store_name: string; // "Gemini File Search (Managed)", "Pinecone (Cloud)", "ChromaDB (Local)"
  mode_description: string; // Human-readable description
}

class OrganizationService {
  /**
   * List all organizations
   */
  async listOrganizations(skip: number = 0, limit: number = 100): Promise<OrganizationListResponse> {
    const response = await api.get('/organizations', {
      params: { skip, limit },
    });
    return response.data;
  }

  /**
   * Get organization by ID
   */
  async getOrganization(orgId: number): Promise<Organization> {
    const response = await api.get(`/organizations/${orgId}`);
    return response.data;
  }

  /**
   * Create new organization
   */
  async createOrganization(data: OrganizationCreate): Promise<Organization> {
    const response = await api.post('/organizations', data);
    return response.data;
  }

  /**
   * Update organization
   */
  async updateOrganization(orgId: number, data: OrganizationUpdate): Promise<Organization> {
    const response = await api.put(`/organizations/${orgId}`, data);
    return response.data;
  }

  /**
   * Activate or deactivate organization
   */
  async setOrganizationActive(orgId: number, isActive: boolean): Promise<Organization> {
    const response = await api.patch(
      `/organizations/${orgId}/activate`,
      { is_active: isActive }
    );
    return response.data;
  }

  /**
   * Delete organization
   */
  async deleteOrganization(orgId: number): Promise<void> {
    await api.delete(`/organizations/${orgId}`);
  }

  /**
   * Get deployment settings for an organization
   */
  async getDeploymentSettings(orgId: number): Promise<DeploymentSettings> {
    const response = await api.get(`/organizations/${orgId}/deployment-settings`);
    return response.data;
  }

  /**
   * Update deployment settings for an organization
   */
  async updateDeploymentSettings(orgId: number, settings: DeploymentSettings): Promise<DeploymentSettings> {
    const response = await api.put(`/organizations/${orgId}/deployment-settings`, settings);
    return response.data;
  }

  /**
   * Get feature availability for an organization based on deployment mode
   */
  async getFeatureAvailability(orgId: number): Promise<FeatureAvailability> {
    const response = await api.get(`/organizations/${orgId}/features`);
    return response.data;
  }
}

export const organizationService = new OrganizationService();
