// API Types

export interface UserContext {
  team?: string;
  role?: string;
}

export interface QueryOptions {
  enable_cache?: boolean;
  top_k?: number;
  filters?: Record<string, any>;
}

export interface ConversationMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface QueryRequest {
  query: string;
  images?: string[]; // Base64 encoded images
  user_context?: UserContext;
  options?: QueryOptions;
  conversation_history?: ConversationMessage[];
}

export interface Source {
  team: string;
  source_file: string;
  chunk_id: string;
  relevance_score: number;
  text_preview: string;
}

export interface EnhancedOutputs {
  diagram_suggested?: boolean;
  diagram_type?: string;
  table_suggested?: boolean;
}

export interface QueryResponse {
  query_id: string;
  query: string;
  answer: string;
  sources: Source[];
  confidence: number;
  enhanced_outputs?: EnhancedOutputs;
  cached: boolean;
  response_time_ms: number;
  metadata?: Record<string, any>;
}

export interface FeedbackRequest {
  query_id: string;
  helpful: boolean;
  rating?: number;
  comment?: string;
}

export interface HealthResponse {
  status: string;
  services: {
    embeddings: boolean;
    vector_store: boolean;
    cache: boolean;
    llm: boolean;
  };
  cache: {
    enabled: boolean;
    hit_rate?: number;
  };
}

// Team Quick Actions Types

export interface QuickAction {
  id: string;
  label: string;
  query: string;
  icon: string;
  description?: string;
}

export interface Team {
  id: string;
  name: string;
  description?: string;
  icon?: string;
  quick_actions: QuickAction[];
}

export interface TeamsData {
  teams: Team[];
}

// UI State Types

export interface QueryHistoryItem {
  id: string;
  query: string;
  answer: string;
  timestamp: number;
  confidence: number;
  sources: Source[];
}

export interface AppState {
  selectedTeam: string | null;
  queryHistory: QueryHistoryItem[];
  darkMode: boolean;
  sidebarCollapsed: boolean;
}
