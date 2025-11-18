import { Card, Tag, Collapse, Typography, Space, Badge } from 'antd';
import { CheckCircleOutlined, ClockCircleOutlined, FileTextOutlined } from '@ant-design/icons';
import ReactMarkdown from 'react-markdown';
import type { QueryResponse } from '../../types';
import './ResponseDisplay.css';

const { Panel } = Collapse;
const { Text } = Typography;

interface ResponseDisplayProps {
  response: QueryResponse;
}

export const ResponseDisplay: React.FC<ResponseDisplayProps> = ({ response }) => {
  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.8) return 'success';
    if (confidence >= 0.6) return 'warning';
    return 'error';
  };

  const getConfidenceLabel = (confidence: number) => {
    if (confidence >= 0.8) return 'High Confidence';
    if (confidence >= 0.6) return 'Medium Confidence';
    return 'Low Confidence';
  };

  return (
    <div className="response-display">
      {/* Query Header */}
      <Card className="query-card" size="small">
        <Space>
          <FileTextOutlined />
          <Text strong>Your Question:</Text>
          <Text>{response.query}</Text>
        </Space>
      </Card>

      {/* Answer Card */}
      <Card className="answer-card">
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          {/* Metadata */}
          <Space wrap>
            <Tag
              icon={<CheckCircleOutlined />}
              color={getConfidenceColor(response.confidence)}
            >
              {getConfidenceLabel(response.confidence)} ({(response.confidence * 100).toFixed(0)}%)
            </Tag>
            <Tag icon={<ClockCircleOutlined />}>
              {response.response_time_ms}ms
            </Tag>
            {response.cached && (
              <Tag color="blue">Cached</Tag>
            )}
            <Tag>{response.sources.length} Sources</Tag>
          </Space>

          {/* Answer */}
          <div className="answer-content">
            <ReactMarkdown>{response.answer}</ReactMarkdown>
          </div>

          {/* Sources */}
          {response.sources.length > 0 && (
            <Collapse ghost>
              <Panel
                header={
                  <Space>
                    <Badge count={response.sources.length} />
                    <Text strong>View Sources</Text>
                  </Space>
                }
                key="sources"
              >
                <Space direction="vertical" size="small" style={{ width: '100%' }}>
                  {response.sources.map((source, index) => (
                    <Card key={index} size="small" className="source-card">
                      <Space direction="vertical" size="small">
                        <Space>
                          <Tag color="blue">{source.team}</Tag>
                          <Text type="secondary">
                            Relevance: {(source.relevance_score * 100).toFixed(1)}%
                          </Text>
                        </Space>
                        <Text type="secondary" className="source-preview">
                          {source.text_preview}
                        </Text>
                      </Space>
                    </Card>
                  ))}
                </Space>
              </Panel>
            </Collapse>
          )}

          {/* Enhanced Outputs Hint */}
          {response.enhanced_outputs?.diagram_suggested && (
            <Card size="small" className="hint-card">
              <Text type="secondary">
                💡 A diagram might help visualize this process.
                {response.enhanced_outputs.diagram_type &&
                  ` Type: ${response.enhanced_outputs.diagram_type}`}
              </Text>
            </Card>
          )}
        </Space>
      </Card>
    </div>
  );
};
