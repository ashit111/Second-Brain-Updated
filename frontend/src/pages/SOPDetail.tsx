import React, { useEffect, useState } from 'react';
import {
  Card,
  Button,
  Space,
  Typography,
  message,
  Spin,
  Tag,
  Descriptions,
  Divider,
  Progress,
  Alert,
  Modal,
} from 'antd';
import {
  ArrowLeftOutlined,
  EditOutlined,
  DeleteOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  FileTextOutlined,
  CloudUploadOutlined,
} from '@ant-design/icons';
import { useNavigate, useParams } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import PublishToRAG from '../components/PublishToRAG';
import { sopService, type SOP } from '../services/sopService';

const { Title, Text } = Typography;

const SOPDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [sop, setSop] = useState<SOP | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (id) {
      loadSOP(parseInt(id));
    }
  }, [id]);

  const loadSOP = async (sopId: number) => {
    setLoading(true);
    try {
      const data = await sopService.getSOP(sopId);
      setSop(data);

      // NOTE: Removed automatic redirect to workflow page
      // Users can now view SOP details even if workflow is incomplete
      // If they want to resume workflow, they can navigate from Dashboard
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to load SOP');
      navigate('/sops');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = () => {
    if (!sop) return;

    Modal.confirm({
      title: 'Delete SOP',
      content: `Are you sure you want to delete "${sop.title}"? This action cannot be undone.`,
      okText: 'Delete',
      okType: 'danger',
      onOk: async () => {
        try {
          await sopService.deleteSOP(sop.id);
          message.success('SOP deleted successfully');
          navigate('/sops');
        } catch (error: any) {
          message.error(error.response?.data?.detail || 'Failed to delete SOP');
        }
      },
    });
  };

  const getStatusTag = (status: string) => {
    const statusConfig: Record<
      string,
      { color: string; icon: React.ReactNode }
    > = {
      draft: { color: 'default', icon: <ClockCircleOutlined /> },
      published: { color: 'success', icon: <CheckCircleOutlined /> },
      archived: { color: 'warning', icon: <FileTextOutlined /> },
    };

    const config = statusConfig[status] || statusConfig.draft;
    return (
      <Tag color={config.color} icon={config.icon}>
        {status.toUpperCase()}
      </Tag>
    );
  };

  const renderQualityScores = () => {
    if (!sop || !sop.quality_scores) return null;

    const scores = sop.quality_scores;
    const dimensions = [
      'completeness',
      'clarity',
      'actionability',
      'structure',
      'grammar',
    ];

    return (
      <Card title="Quality Scores" style={{ marginBottom: 24 }}>
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          {/* Overall Score */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
              <Text strong style={{ fontSize: 16 }}>
                Overall Score
              </Text>
              <Tag
                color={
                  scores.overall >= 0.9
                    ? 'success'
                    : scores.overall >= 0.8
                    ? 'warning'
                    : 'error'
                }
                style={{ fontSize: 14, padding: '4px 12px' }}
              >
                {(scores.overall * 100).toFixed(0)}%
              </Tag>
            </div>
            <Progress
              percent={scores.overall * 100}
              status={scores.overall >= 0.9 ? 'success' : 'normal'}
              strokeColor={
                scores.overall >= 0.9
                  ? '#52c41a'
                  : scores.overall >= 0.8
                  ? '#faad14'
                  : '#ff4d4f'
              }
            />
            {scores.passed ? (
              <Alert
                message="Quality check passed!"
                description="This SOP meets the 90% quality threshold and is ready for RAG publication."
                type="success"
                showIcon
                style={{ marginTop: 12 }}
              />
            ) : (
              <Alert
                message="Quality check not passed"
                description={`Score ${(scores.overall * 100).toFixed(
                  0
                )}% is below 90% threshold. Consider regenerating the SOP.`}
                type="warning"
                showIcon
                style={{ marginTop: 12 }}
              />
            )}
          </div>

          <Divider />

          {/* Individual Dimensions */}
          {dimensions.map((dim) => {
            const dimension = scores[dim];
            if (!dimension) return null;

            return (
              <div key={dim}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text strong style={{ textTransform: 'capitalize' }}>
                    {dim}
                    <Text type="secondary" style={{ fontSize: 12, marginLeft: 8 }}>
                      (Weight: {(dimension.weight * 100).toFixed(0)}%)
                    </Text>
                  </Text>
                  <Tag
                    color={
                      dimension.score >= 0.9
                        ? 'success'
                        : dimension.score >= 0.8
                        ? 'warning'
                        : 'error'
                    }
                  >
                    {(dimension.score * 100).toFixed(0)}%
                  </Tag>
                </div>
                <Progress
                  percent={dimension.score * 100}
                  status={dimension.score >= 0.9 ? 'success' : 'normal'}
                  showInfo={false}
                  size="small"
                />
                {dimension.feedback && (
                  <Text type="secondary" style={{ fontSize: 12, display: 'block', marginTop: 4 }}>
                    {dimension.feedback}
                  </Text>
                )}
              </div>
            );
          })}

          {/* Suggestions */}
          {scores.suggestions && scores.suggestions.length > 0 && (
            <>
              <Divider />
              <div>
                <Text strong>Suggestions for Improvement:</Text>
                <ul style={{ marginTop: 8, marginBottom: 0 }}>
                  {scores.suggestions.map((suggestion: string, index: number) => (
                    <li key={index}>
                      <Text type="secondary">{suggestion}</Text>
                    </li>
                  ))}
                </ul>
              </div>
            </>
          )}
        </Space>
      </Card>
    );
  };

  if (loading) {
    return (
      <div style={{ padding: '24px', display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '400px' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!sop) {
    return null;
  }

  return (
    <div style={{ padding: '0 24px 24px' }}>
      {/* Header */}
      <div style={{ marginBottom: 24, display: 'flex', alignItems: 'center', gap: 16 }}>
        <Button
          icon={<ArrowLeftOutlined />}
          onClick={() => navigate(-1)}
        >
          Back
        </Button>
        <Title level={3} style={{ margin: 0 }}>
          {sop.title}
        </Title>
      </div>
        {/* Header Actions */}
        <Card style={{ marginBottom: 24 }}>
          <Space
            style={{ width: '100%', justifyContent: 'space-between' }}
            wrap
          >
            <Space>
              {getStatusTag(sop.status)}
              {sop.is_published_to_rag && (
                <Tag color="blue" icon={<CloudUploadOutlined />}>
                  Published to RAG
                </Tag>
              )}
              {sop.passed_quality_check && (
                <Tag color="success" icon={<CheckCircleOutlined />}>
                  Quality Verified
                </Tag>
              )}
            </Space>
            <Space>
              <PublishToRAG
                sopId={sop.id}
                sopTitle={sop.title}
                qualityScore={sop.quality_score || undefined}
                passedQualityCheck={sop.passed_quality_check}
                isPublished={sop.is_published_to_rag}
                onPublishComplete={() => loadSOP(sop.id)}
              />
              <Button
                icon={<EditOutlined />}
                onClick={() => navigate(`/sops/${sop.id}/edit`)}
              >
                Edit
              </Button>
              <Button
                danger
                icon={<DeleteOutlined />}
                onClick={handleDelete}
              >
                Delete
              </Button>
            </Space>
          </Space>
        </Card>

        {/* Metadata */}
        <Card title="SOP Details" style={{ marginBottom: 24 }}>
          <Descriptions column={2} bordered>
            <Descriptions.Item label="Title">{sop.title}</Descriptions.Item>
            <Descriptions.Item label="Status">
              {getStatusTag(sop.status)}
            </Descriptions.Item>
            <Descriptions.Item label="Created">
              {new Date(sop.created_at).toLocaleString()}
            </Descriptions.Item>
            <Descriptions.Item label="Last Updated">
              {new Date(sop.updated_at).toLocaleString()}
            </Descriptions.Item>
            {sop.description && (
              <Descriptions.Item label="Description" span={2}>
                {sop.description}
              </Descriptions.Item>
            )}
            <Descriptions.Item label="Input Method">
              <Tag>{sop.input_method || 'manual'}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="Word Count">
              {sop.word_count?.toLocaleString() || 'N/A'}
            </Descriptions.Item>
            {sop.quality_score !== null && (
              <Descriptions.Item label="Quality Score">
                <Tag
                  color={
                    sop.quality_score >= 0.9
                      ? 'success'
                      : sop.quality_score >= 0.8
                      ? 'warning'
                      : 'error'
                  }
                >
                  {(sop.quality_score * 100).toFixed(0)}%
                </Tag>
              </Descriptions.Item>
            )}
            <Descriptions.Item label="Estimated Chunks">
              {sop.estimated_chunks || 'N/A'}
            </Descriptions.Item>
            {sop.metadata?.category && (
              <Descriptions.Item label="Category">
                <Tag>{sop.metadata.category}</Tag>
              </Descriptions.Item>
            )}
            {sop.metadata?.team && (
              <Descriptions.Item label="Team">
                <Tag>{sop.metadata.team}</Tag>
              </Descriptions.Item>
            )}
            {sop.metadata?.keywords && sop.metadata.keywords.length > 0 && (
              <Descriptions.Item label="Keywords" span={2}>
                <Space wrap>
                  {sop.metadata.keywords.map((keyword: string) => (
                    <Tag key={keyword}>{keyword}</Tag>
                  ))}
                </Space>
              </Descriptions.Item>
            )}
          </Descriptions>
        </Card>

        {/* Quality Scores */}
        {renderQualityScores()}

        {/* Content */}
        <Card title="SOP Content">
          <div
            style={{
              background: '#fafafa',
              padding: '24px',
              borderRadius: '8px',
              minHeight: '400px',
            }}
          >
            <ReactMarkdown>{sop.content}</ReactMarkdown>
          </div>
        </Card>
    </div>
  );
};

export default SOPDetail;
