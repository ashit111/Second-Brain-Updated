import React, { useState, useEffect } from 'react';
import {
  Button,
  Modal,
  Steps,
  Progress,
  Alert,
  Space,
  Typography,
  Spin,
  message,
  Tag,
} from 'antd';
import {
  CloudUploadOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  WarningOutlined,
  CloseCircleOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '../store/authStore';

const { Text, Title, Paragraph } = Typography;

interface PublishToRAGProps {
  sopId: number;
  sopTitle: string;
  qualityScore?: number;
  passedQualityCheck: boolean;
  isPublished: boolean;
  onPublishComplete?: () => void;
}

interface RAGStatus {
  sop_id: number;
  is_published: boolean;
  chunks_count: number;
  ready_for_publish: boolean;
  quality_score?: number;
  passed_quality_check: boolean;
  word_count: number;
  estimated_chunks: number;
}

interface PublishResult {
  status: string;
  sop_id: number;
  sop_title: string;
  chunks_created: number;
  vectors_uploaded: number;
  vectors_verified: number;
  total_words: number;
  average_chunk_size: number;
  quality_score?: number;
  namespace: string;
}

const PublishToRAG: React.FC<PublishToRAGProps> = ({
  sopId,
  sopTitle,
  qualityScore,
  passedQualityCheck,
  isPublished,
  onPublishComplete,
}) => {
  const [showModal, setShowModal] = useState(false);
  const [loading, setLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [ragStatus, setRagStatus] = useState<RAGStatus | null>(null);
  const [publishResult, setPublishResult] = useState<PublishResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const steps = [
    {
      title: 'Quality Check',
      description: 'Verify SOP quality >= 90%',
    },
    {
      title: 'Chunking',
      description: '800 words/chunk, 150 overlap',
    },
    {
      title: 'Embedding',
      description: '384-dim vectors (all-MiniLM-L6-v2)',
    },
    {
      title: 'Upload',
      description: 'Upsert to Pinecone',
    },
    {
      title: 'Verification',
      description: 'Confirm successful upload',
    },
  ];

  // Load RAG status
  useEffect(() => {
    if (showModal) {
      loadRAGStatus();
    }
  }, [showModal]);

  const loadRAGStatus = async () => {
    try {
      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      const response = await fetch(
        `http://localhost:8000/api/v1/rag/status/${sopId}`,
        {
          headers: {
            Authorization: `Bearer ${authData?.state?.token}`,
          },
        }
      );

      if (!response.ok) {
        throw new Error('Failed to load RAG status');
      }

      const data = await response.json();
      setRagStatus(data);
    } catch (error: any) {
      message.error(error.message || 'Failed to load RAG status');
    }
  };

  const handlePublish = async () => {
    setLoading(true);
    setError(null);
    setCurrentStep(0);
    setPublishResult(null);

    try {
      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      // Animate through steps
      for (let i = 0; i < steps.length; i++) {
        setCurrentStep(i);
        await new Promise((resolve) => setTimeout(resolve, 800));
      }

      const response = await fetch(
        `http://localhost:8000/api/v1/rag/publish/${sopId}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${authData?.state?.token}`,
          },
          body: JSON.stringify({ force: false }),
        }
      );

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to publish to RAG');
      }

      const result = await response.json();
      setPublishResult(result);
      setCurrentStep(steps.length); // Complete

      message.success('Successfully published to RAG system!');

      // Reload status
      await loadRAGStatus();

      if (onPublishComplete) {
        onPublishComplete();
      }
    } catch (error: any) {
      setError(error.message || 'Failed to publish to RAG');
      message.error(error.message || 'Failed to publish to RAG');
    } finally {
      setLoading(false);
    }
  };

  const handleUnpublish = async () => {
    Modal.confirm({
      title: 'Unpublish from RAG',
      content: `Are you sure you want to remove "${sopTitle}" from the RAG system? This will delete all vectors and chunks.`,
      okText: 'Unpublish',
      okType: 'danger',
      onOk: async () => {
        try {
          const token = localStorage.getItem('auth-storage');
          const authData = token ? JSON.parse(token) : null;

          const response = await fetch(
            `http://localhost:8000/api/v1/rag/unpublish/${sopId}`,
            {
              method: 'DELETE',
              headers: {
                Authorization: `Bearer ${authData?.state?.token}`,
              },
            }
          );

          if (!response.ok) {
            throw new Error('Failed to unpublish from RAG');
          }

          message.success('Successfully unpublished from RAG');
          setShowModal(false);

          if (onPublishComplete) {
            onPublishComplete();
          }
        } catch (error: any) {
          message.error(error.message || 'Failed to unpublish from RAG');
        }
      },
    });
  };

  const canPublish = passedQualityCheck && qualityScore && qualityScore >= 0.9;

  return (
    <>
      <Button
        type={isPublished ? 'default' : 'primary'}
        icon={<CloudUploadOutlined />}
        onClick={() => setShowModal(true)}
        disabled={!canPublish && !isPublished}
      >
        {isPublished ? 'RAG Published' : 'Publish to RAG'}
      </Button>

      <Modal
        title={
          <Space>
            <CloudUploadOutlined style={{ fontSize: 24, color: '#1890ff' }} />
            <span>Publish to RAG System</span>
          </Space>
        }
        open={showModal}
        onCancel={() => !loading && setShowModal(false)}
        footer={null}
        width={700}
        maskClosable={!loading}
      >
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          {/* SOP Info */}
          <div>
            <Title level={5}>{sopTitle}</Title>
            {ragStatus && (
              <Space size="middle">
                <Text type="secondary">
                  Word Count: {ragStatus.word_count.toLocaleString()}
                </Text>
                <Text type="secondary">
                  Estimated Chunks: {ragStatus.estimated_chunks}
                </Text>
                {ragStatus.quality_score && (
                  <Tag
                    color={
                      ragStatus.quality_score >= 0.9
                        ? 'success'
                        : ragStatus.quality_score >= 0.8
                        ? 'warning'
                        : 'error'
                    }
                  >
                    Quality: {(ragStatus.quality_score * 100).toFixed(0)}%
                  </Tag>
                )}
              </Space>
            )}
          </div>

          {/* Status Alerts */}
          {isPublished && ragStatus && (
            <Alert
              message="Already Published"
              description={
                <div>
                  This SOP is currently published to the RAG system with{' '}
                  {ragStatus.chunks_count} chunks.
                  <br />
                  You can unpublish to remove it, or republish to update vectors after
                  content changes.
                </div>
              }
              type="info"
              showIcon
              icon={<CheckCircleOutlined />}
            />
          )}

          {!canPublish && !isPublished && (
            <Alert
              message="Cannot Publish"
              description={
                <div>
                  {!passedQualityCheck && (
                    <div>Quality validation not passed. Please validate SOP quality first.</div>
                  )}
                  {passedQualityCheck && qualityScore && qualityScore < 0.9 && (
                    <div>
                      Quality score {(qualityScore * 100).toFixed(0)}% is below 90% threshold.
                      Please regenerate SOP to improve quality.
                    </div>
                  )}
                </div>
              }
              type="warning"
              showIcon
              icon={<WarningOutlined />}
            />
          )}

          {canPublish && !isPublished && (
            <Alert
              message="Ready to Publish"
              description={`This SOP passed quality validation with ${
                (qualityScore || 0) * 100
              }% score and is ready to be published to the RAG system.`}
              type="success"
              showIcon
              icon={<CheckCircleOutlined />}
            />
          )}

          {/* Error Alert */}
          {error && (
            <Alert
              message="Publishing Failed"
              description={error}
              type="error"
              showIcon
              icon={<CloseCircleOutlined />}
              closable
              onClose={() => setError(null)}
            />
          )}

          {/* Progress Steps */}
          {loading && (
            <div>
              <Steps
                current={currentStep}
                items={steps.map((step, index) => ({
                  title: step.title,
                  description: step.description,
                  icon:
                    index === currentStep ? (
                      <LoadingOutlined />
                    ) : index < currentStep ? (
                      <CheckCircleOutlined />
                    ) : undefined,
                }))}
                direction="vertical"
              />
            </div>
          )}

          {/* Success Result */}
          {publishResult && !loading && (
            <Alert
              message="Publishing Complete!"
              description={
                <Space direction="vertical" size="small" style={{ width: '100%' }}>
                  <Text>
                    <strong>Chunks Created:</strong> {publishResult.chunks_created}
                  </Text>
                  <Text>
                    <strong>Vectors Uploaded:</strong> {publishResult.vectors_uploaded}
                  </Text>
                  <Text>
                    <strong>Vectors Verified:</strong> {publishResult.vectors_verified}
                  </Text>
                  <Text>
                    <strong>Average Chunk Size:</strong>{' '}
                    {publishResult.average_chunk_size} words
                  </Text>
                  <Text>
                    <strong>Namespace:</strong> {publishResult.namespace}
                  </Text>
                </Space>
              }
              type="success"
              showIcon
            />
          )}

          {/* Action Buttons */}
          <Space style={{ width: '100%', justifyContent: 'flex-end' }}>
            {!loading && (
              <>
                <Button onClick={() => setShowModal(false)}>Close</Button>

                {isPublished ? (
                  <>
                    <Button onClick={handleUnpublish} danger>
                      Unpublish
                    </Button>
                    <Button type="primary" onClick={handlePublish} disabled={!canPublish}>
                      Republish
                    </Button>
                  </>
                ) : (
                  <Button
                    type="primary"
                    icon={<CloudUploadOutlined />}
                    onClick={handlePublish}
                    disabled={!canPublish}
                  >
                    Publish to RAG
                  </Button>
                )}
              </>
            )}

            {loading && (
              <Button type="primary" disabled icon={<LoadingOutlined />}>
                Publishing...
              </Button>
            )}
          </Space>
        </Space>
      </Modal>
    </>
  );
};

export default PublishToRAG;
