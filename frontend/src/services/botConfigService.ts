/**
 * Bot Configuration Service
 * API calls for bot configuration management
 */
import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

export interface BotConfig {
  id: number;
  organization_id: number;
  base_prompt: string;
  tone: string;
  response_format: string;
  context_retention: boolean;
  sensitive_topics_filtering: boolean;
  max_tokens: number;
  temperature: number;
  top_p: number;
  advanced_settings: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface BotConfigUpdate {
  base_prompt?: string;
  tone?: string;
  response_format?: string;
  context_retention?: boolean;
  sensitive_topics_filtering?: boolean;
  max_tokens?: number;
  temperature?: number;
  top_p?: number;
  advanced_settings?: Record<string, any>;
}

class BotConfigService {
  /**
   * Get bot configuration for current organization
   */
  async getConfig(): Promise<BotConfig> {
    const token = localStorage.getItem('spinach_access_token');
    const response = await axios.get(`${API_BASE_URL}/bot-config`, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  }

  /**
   * Update bot configuration
   */
  async updateConfig(config: BotConfigUpdate): Promise<BotConfig> {
    const token = localStorage.getItem('spinach_access_token');
    const response = await axios.put(`${API_BASE_URL}/bot-config`, config, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  }

  /**
   * Reset bot configuration to defaults
   */
  async resetConfig(): Promise<BotConfig> {
    const token = localStorage.getItem('spinach_access_token');
    const response = await axios.post(
      `${API_BASE_URL}/bot-config/reset`,
      { confirm: true },
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );
    return response.data;
  }
}

export const botConfigService = new BotConfigService();
