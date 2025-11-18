import api from './api';

export interface SOP {
  id: number;
  title: string;
  description: string | null;
  content: string;
  organization_id: number;
  team_id: number | null;
  creator_id: number;
  status: string;
  is_published_to_rag: boolean;
  quality_score: number | null;
  quality_scores: any;
  passed_quality_check: boolean;
  metadata: any;
  input_method: string | null;
  word_count: number | null;
  estimated_chunks: number | null;
  created_at: string;
  updated_at: string;
  workflow_type: string | null;  // 'create', 'update', 'import'
  workflow_step: number | null;   // Current step index (0-4)
  workflow_completed: boolean;    // True when published to RAG
  deployment_mode?: string;       // 'online' or 'offline'
  rag_provider?: string;          // 'gemini' or 'proprietary'
  organization_name?: string;     // Organization/Instance name
}

export interface SOPListResponse {
  sops: SOP[];
  total: number;
  skip: number;
  limit: number;
}

export interface SOPStats {
  total_sops: number;
  draft: number;
  published: number;
  archived: number;
  published_to_rag: number;
  avg_quality_score: number;
}

export interface CreateSOPData {
  title: string;
  description?: string;
  content: string;
  team_id?: number;
  input_method?: string;
  metadata?: any;
}

export interface UpdateSOPData {
  title?: string;
  description?: string;
  content?: string;
  team_id?: number;
  status?: string;
  metadata?: any;
}

class SOPService {
  async createSOP(data: CreateSOPData): Promise<SOP> {
    const response = await api.post('/sops', data);
    return response.data;
  }

  async getSOP(sopId: number): Promise<SOP> {
    const response = await api.get(`/sops/${sopId}`);
    return response.data;
  }

  async listSOPs(params?: {
    team_id?: number;
    status?: string;
    search?: string;
    skip?: number;
    limit?: number;
  }): Promise<SOPListResponse> {
    const response = await api.get('/sops', { params });
    return response.data;
  }

  async updateSOP(sopId: number, data: UpdateSOPData): Promise<SOP> {
    const response = await api.put(`/sops/${sopId}`, data);
    return response.data;
  }

  async deleteSOP(sopId: number): Promise<void> {
    await api.delete(`/sops/${sopId}`);
  }

  async getStats(): Promise<SOPStats> {
    const response = await api.get('/sops/stats/overview');
    return response.data;
  }
}

export const sopService = new SOPService();
