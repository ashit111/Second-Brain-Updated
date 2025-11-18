import { useState } from 'react';
import { Layout, Typography, Space, Spin, Alert, Button } from 'antd';
import { useQuery, useMutation } from '@tanstack/react-query';
import { RobotOutlined, ReloadOutlined } from '@ant-design/icons';
import { apiService } from '../services/api';
import { useAppStore } from '../store/useAppStore';
import { ChatInput } from './Chat/ChatInput';
import { ResponseDisplay } from './ResponseDisplay/ResponseDisplay';
import { TeamTabs } from './TeamTabs/TeamTabs';
import { FeedbackWidget } from './FeedbackWidget/FeedbackWidget';
import type { QueryRequest, QueryResponse, FeedbackRequest } from '../types';

const { Content, Footer } = Layout;
const { Title, Text } = Typography;

interface ChatMessage {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  images?: string[];
  response?: QueryResponse;
  timestamp: number;
}

export function BotInteractionPanel() {
  const { selectedTeam, addToHistory, isLoading, setIsLoading } = useAppStore();
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);

  // Fetch teams data
  const {
    data: teamsData,
    isLoading: teamsLoading,
    error: teamsError,
    refetch: refetchTeams,
  } = useQuery({
    queryKey: ['teams'],
    queryFn: apiService.getTeams,
    retry: 1,
    refetchOnWindowFocus: false,
  });

  // Query mutation
  const queryMutation = useMutation({
    mutationFn: (request: QueryRequest) => apiService.query(request),
    onSuccess: (data) => {
      // Add assistant response to chat
      setChatMessages(prev => [
        ...prev,
        {
          id: data.query_id,
          type: 'assistant',
          content: data.answer,
          response: data,
          timestamp: Date.now(),
        }
      ]);

      setError(null);
      setIsLoading(false);

      // Add to history
      addToHistory({
        id: data.query_id,
        query: data.query,
        answer: data.answer,
        timestamp: Date.now(),
        confidence: data.confidence,
        sources: data.sources,
      });
    },
    onError: (error: any) => {
      setError(error.response?.data?.detail || 'Failed to process query. Please try again.');
      setIsLoading(false);
    },
  });

  // Feedback mutation
  const feedbackMutation = useMutation({
    mutationFn: (feedback: FeedbackRequest) => apiService.submitFeedback(feedback),
  });

  const handleQuery = (query: string, images?: string[]) => {
    setIsLoading(true);
    setError(null);

    // Add user message to chat immediately
    setChatMessages(prev => [
      ...prev,
      {
        id: `user-${Date.now()}`,
        type: 'user',
        content: query,
        images,
        timestamp: Date.now(),
      }
    ]);

    // Build conversation history from chat messages (excluding current query)
    const conversationHistory = chatMessages.slice(-6).map(msg => ({
      role: msg.type as 'user' | 'assistant',
      content: msg.type === 'assistant' && msg.response
        ? msg.response.answer
        : msg.content
    }));

    const request: QueryRequest = {
      query,
      images,
      user_context: selectedTeam
        ? {
            team: teamsData?.teams.find((t: any) => t.id === selectedTeam)?.name,
          }
        : undefined,
      conversation_history: conversationHistory.length > 0 ? conversationHistory : undefined,
    };

    queryMutation.mutate(request);
  };

  const handleQuickAction = (query: string) => {
    handleQuery(query);
  };

  const handleFeedback = async (feedback: FeedbackRequest) => {
    await feedbackMutation.mutateAsync(feedback);
  };

  if (teamsLoading) {
    return (
      <div className="loading-container">
        <Spin size="large" tip="Loading Second Brain Knowledge Bot..." />
      </div>
    );
  }

  return (
    <Layout className="app-layout" style={{ minHeight: 'calc(100vh - 200px)', background: '#f5f5f5' }}>
      <Content className="app-content">
        <div className="content-container">
          {teamsError && (
            <Alert
              message="Failed to load teams"
              description={
                (teamsError as any)?.response?.status === 401
                  ? "Authentication failed. Please try logging out and logging back in."
                  : (teamsError as any)?.response?.data?.detail || "Backend API is not available. Please ensure the backend server is running."
              }
              type="warning"
              showIcon
              action={
                <Button size="small" onClick={() => refetchTeams()}>
                  <ReloadOutlined /> Retry
                </Button>
              }
              style={{ marginBottom: 24 }}
            />
          )}

          {/* Team Tabs - Only show when no chat messages */}
          {teamsData && chatMessages.length === 0 && (
            <TeamTabs
              teams={teamsData.teams}
              onQuickActionClick={handleQuickAction}
            />
          )}

          {/* Error Display */}
          {error && (
            <Alert
              message="Error"
              description={error}
              type="error"
              closable
              onClose={() => setError(null)}
              style={{ marginBottom: 24 }}
            />
          )}

          {/* Chat Messages */}
          {chatMessages.length > 0 && (
            <div className="chat-messages">
              {chatMessages.map((message) => (
                <div key={message.id}>
                  <div className={`message-bubble ${message.type === 'user' ? 'user-message' : 'assistant-message'}`}>
                    {message.type === 'user' ? (
                      <div>
                        {message.images && message.images.length > 0 && (
                          <div className="message-images">
                            <Space size="small" wrap>
                              {message.images.map((img, idx) => (
                                <img
                                  key={idx}
                                  src={img}
                                  alt={`Attachment ${idx + 1}`}
                                  style={{
                                    maxWidth: '200px',
                                    maxHeight: '200px',
                                    borderRadius: '8px',
                                    marginBottom: '8px',
                                  }}
                                />
                              ))}
                            </Space>
                          </div>
                        )}
                        {message.content && <Text style={{ color: 'white' }}>{message.content}</Text>}
                      </div>
                    ) : (
                      <div>
                        {message.response && <ResponseDisplay response={message.response} />}
                        {message.response && (
                          <FeedbackWidget
                            queryId={message.response.query_id}
                            onFeedbackSubmit={handleFeedback}
                          />
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Welcome Message */}
          {chatMessages.length === 0 && !isLoading && (
            <div className="welcome-message">
              <RobotOutlined className="welcome-icon" />
              <Title level={4}>Welcome to Second Brain Knowledge Bot!</Title>
              <Text type="secondary">
                Select a team above to see quick actions, or ask any question about your knowledge base below.
              </Text>
            </div>
          )}

          {/* Loading Indicator */}
          {isLoading && (
            <div className="query-loading">
              <Spin size="large" tip="Processing your query..." />
            </div>
          )}
        </div>
      </Content>

      {/* Footer with Chat Input */}
      <Footer className="app-footer" style={{ padding: '16px 24px', background: '#fff', borderTop: '1px solid #f0f0f0' }}>
        <div className="footer-container" style={{ maxWidth: '1200px', margin: '0 auto' }}>
          <ChatInput onSubmit={handleQuery} isLoading={isLoading} />
        </div>
      </Footer>
    </Layout>
  );
}
