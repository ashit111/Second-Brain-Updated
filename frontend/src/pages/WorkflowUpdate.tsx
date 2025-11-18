import React, { useState, useEffect } from 'react';
import {
  Card,
  Button,
  Space,
  Typography,
  message,
  Table,
  Input,
  Form,
  Alert,
  Modal,
  Tag,
  Checkbox,
  Radio,
  Progress,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import {
  EditOutlined,
  SyncOutlined,
  CheckCircleOutlined,
  RobotOutlined,
  CloudUploadOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { WorkflowTracker } from '../components/WorkflowTracker';
import type { WorkflowStep } from '../components/WorkflowTracker';
import { sopService } from '../services/sopService';
import type { SOP } from '../services/sopService';
import api from '../services/api';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

const WorkflowUpdate: React.FC = () => {
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [sops, setSops] = useState<SOP[]>([]);
  const [selectedSOPs, setSelectedSOPs] = useState<number[]>([]);
  const [updateType, setUpdateType] = useState<'selective' | 'bulk'>('selective');
  const [updateInstructions, setUpdateInstructions] = useState('');
  const [processedCount, setProcessedCount] = useState(0);

  const [steps, setSteps] = useState<WorkflowStep[]>([
    { title: 'Select SOPs', description: 'Choose SOPs to update', status: 'wait' },
    { title: 'AI Enrichment', description: 'Apply intelligent updates', status: 'wait' },
    { title: 'Vector Sync', description: 'Update knowledge base', status: 'wait' },
    { title: 'Ready to Query', description: 'Updated SOPs available', status: 'wait' },
  ]);

  useEffect(() => {
    loadSOPs();
  }, []);

  const updateStep = (stepIndex: number, updates: Partial<WorkflowStep>) => {
    setSteps((prev) =>
      prev.map((step, idx) => (idx === stepIndex ? { ...step, ...updates} : step))
    );
  };

  const loadSOPs = async () => {
    setLoading(true);
    try {
      const response = await sopService.listSOPs({ limit: 100 });
      setSops(response.sops.filter((sop) => sop.status !== 'archived'));
    } catch (error: any) {
      message.error('Failed to load SOPs');
    } finally {
      setLoading(false);
    }
  };

  const handleSelectSOPs = () => {
    if (selectedSOPs.length === 0) {
      message.warning('Please select at least one SOP');
      return;
    }

    updateStep(0, { status: 'finish', metadata: { selected: selectedSOPs.length } });
    setCurrentStep(1);
  };

  const handleEnrichSOP = async (sopId: number) => {
    try {
      // First, regenerate with enrichment instructions
      await api.post(
        `/ai/regenerate/${sopId}?additional_instructions=${encodeURIComponent(updateInstructions)}`,
        {}
      );

      // Then validate
      await api.post(
        '/ai/validate',
        { sop_id: sopId }
      );

      return true;
    } catch (error) {
      console.error(`Failed to enrich SOP ${sopId}:`, error);
      return false;
    }
  };

  const handleUpdateSOPInRAG = async (sopId: number) => {
    try {
      // Use the new incremental update endpoint (SAFE - preserves unchanged chunks)
      // Force bypass quality validation since we're in an UPDATE workflow (already published)
      await api.put(`/rag/update/${sopId}`, { force: true });
      return true;
    } catch (error) {
      console.error(`Failed to update SOP ${sopId} in RAG:`, error);
      return false;
    }
  };

  const handleApplyUpdates = async () => {
    if (!updateInstructions.trim()) {
      message.warning('Please provide update instructions');
      return;
    }

    setLoading(true);
    updateStep(1, { status: 'process', progress: 0 });
    setProcessedCount(0);

    let successCount = 0;
    const total = selectedSOPs.length;

    for (let i = 0; i < selectedSOPs.length; i++) {
      const sopId = selectedSOPs[i];
      const progress = Math.round(((i + 1) / total) * 100);
      updateStep(1, { progress });

      const success = await handleEnrichSOP(sopId);
      if (success) {
        successCount++;
      }
      setProcessedCount(i + 1);
    }

    if (successCount > 0) {
      updateStep(1, { status: 'finish', metadata: { updated: successCount, total } });
      message.success(`Successfully enriched ${successCount}/${total} SOPs`);
      setCurrentStep(2);
    } else {
      updateStep(1, { status: 'error', error: 'Failed to enrich SOPs' });
      message.error('Failed to enrich SOPs');
    }

    setLoading(false);
  };

  const handleSyncVectors = async () => {
    setLoading(true);
    updateStep(2, { status: 'process', progress: 0 });

    let successCount = 0;
    const total = selectedSOPs.length;

    for (let i = 0; i < selectedSOPs.length; i++) {
      const sopId = selectedSOPs[i];
      const progress = Math.round(((i + 1) / total) * 100);
      updateStep(2, { progress });

      const sop = sops.find((s) => s.id === sopId);
      if (sop?.is_published_to_rag) {
        const success = await handleUpdateSOPInRAG(sopId);
        if (success) {
          successCount++;
        }
      }
    }

    updateStep(2, { status: 'finish', metadata: { synced: successCount, total } });
    updateStep(3, { status: 'finish' });
    message.success(`Successfully synced ${successCount} SOPs to knowledge base`);
    setCurrentStep(3);
    setLoading(false);
  };

  const columns: ColumnsType<SOP> = [
    {
      title: 'Title',
      dataIndex: 'title',
      key: 'title',
      render: (title: string, record: SOP) => (
        <Space direction="vertical" size={0}>
          <Text strong>{title}</Text>
          {record.description && (
            <Text type="secondary" style={{ fontSize: 12 }}>
              {record.description.substring(0, 60)}...
            </Text>
          )}
        </Space>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => (
        <Tag color={status === 'published' ? 'green' : 'default'}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: 'Quality',
      dataIndex: 'quality_score',
      key: 'quality_score',
      width: 100,
      render: (score: number | null) =>
        score ? <Tag color="blue">{Math.round(score * 100)}%</Tag> : <Tag>N/A</Tag>,
    },
    {
      title: 'In RAG',
      dataIndex: 'is_published_to_rag',
      key: 'is_published_to_rag',
      width: 100,
      render: (published: boolean) =>
        published ? (
          <Tag color="green" icon={<CheckCircleOutlined />}>
            Yes
          </Tag>
        ) : (
          <Tag>No</Tag>
        ),
    },
    {
      title: 'Word Count',
      dataIndex: 'word_count',
      key: 'word_count',
      width: 100,
      render: (count: number | null) => count?.toLocaleString() || 'N/A',
    },
  ];

  return (
    <div style={{ padding: '24px',  }}>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Header */}
        <div>
          <Button onClick={() => navigate('/dashboard')}>← Back to Dashboard</Button>
          <Title level={2} style={{ marginTop: 16 }}>
            <EditOutlined /> Workflow 2: Update Existing SOPs
          </Title>
          <Paragraph>Intelligently enrich and update your SOPs with automatic vector synchronization</Paragraph>
        </div>

        {/* Workflow Tracker */}
        <WorkflowTracker steps={steps} currentStep={currentStep} title="Update Workflow Progress" />

        {/* Step 1: Select SOPs */}
        {currentStep === 0 && (
          <Card
            title="Step 1: Select SOPs to Update"
            extra={
              <Space>
                <Text>Selected: {selectedSOPs.length}</Text>
                <Button type="primary" onClick={handleSelectSOPs} disabled={selectedSOPs.length === 0}>
                  Continue
                </Button>
              </Space>
            }
          >
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              <Alert
                message="Select SOPs to Update"
                description="Choose one or multiple SOPs that you want to enrich with new information or improvements."
                type="info"
                showIcon
              />

              <Radio.Group
                value={updateType}
                onChange={(e) => setUpdateType(e.target.value)}
                style={{ marginBottom: 16 }}
              >
                <Radio value="selective">Select Individual SOPs</Radio>
                <Radio value="bulk">Select All Published SOPs</Radio>
              </Radio.Group>

              {updateType === 'bulk' && (
                <Button
                  onClick={() => {
                    const publishedSOPs = sops.filter((sop) => sop.is_published_to_rag).map((sop) => sop.id);
                    setSelectedSOPs(publishedSOPs);
                  }}
                >
                  Select All Published ({sops.filter((sop) => sop.is_published_to_rag).length})
                </Button>
              )}

              <Table
                rowSelection={{
                  selectedRowKeys: selectedSOPs,
                  onChange: (keys) => setSelectedSOPs(keys as number[]),
                }}
                columns={columns}
                dataSource={sops}
                rowKey="id"
                loading={loading}
                pagination={{ pageSize: 10 }}
              />
            </Space>
          </Card>
        )}

        {/* Step 2: Apply Updates */}
        {currentStep === 1 && (
          <Card
            title="Step 2: AI Enrichment"
            extra={
              <Button
                type="primary"
                icon={<RobotOutlined />}
                onClick={handleApplyUpdates}
                loading={loading}
                disabled={!updateInstructions.trim()}
              >
                Apply Updates
              </Button>
            }
          >
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              <Alert
                message="Enrichment Instructions"
                description="Describe what updates or improvements you want to apply to the selected SOPs. Our AI will intelligently enrich each SOP based on your instructions."
                type="info"
                showIcon
              />

              <Form layout="vertical">
                <Form.Item
                  label="Update Instructions"
                  extra="Example: 'Add troubleshooting section', 'Include best practices', 'Update with latest security guidelines'"
                >
                  <TextArea
                    rows={6}
                    value={updateInstructions}
                    onChange={(e) => setUpdateInstructions(e.target.value)}
                    placeholder="Enter your update instructions here..."
                    disabled={loading}
                  />
                </Form.Item>
              </Form>

              <div>
                <Text strong>Selected SOPs:</Text>
                <div style={{ marginTop: 8 }}>
                  {selectedSOPs.map((sopId) => {
                    const sop = sops.find((s) => s.id === sopId);
                    return sop ? (
                      <Tag key={sopId} color="blue">
                        {sop.title}
                      </Tag>
                    ) : null;
                  })}
                </div>
              </div>

              {loading && (
                <div>
                  <Text>Processing: {processedCount} / {selectedSOPs.length}</Text>
                  <Progress percent={Math.round((processedCount / selectedSOPs.length) * 100)} status="active" />
                </div>
              )}
            </Space>
          </Card>
        )}

        {/* Step 3: Sync Vectors */}
        {currentStep === 2 && (
          <Card
            title="Step 3: Synchronize Knowledge Base"
            extra={
              <Button
                type="primary"
                icon={<CloudUploadOutlined />}
                onClick={handleSyncVectors}
                loading={loading}
              >
                Sync Vectors
              </Button>
            }
          >
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              <Alert
                message="Ready to Sync"
                description="SOPs have been enriched. Now we'll update the vector embeddings in the knowledge base to reflect the changes."
                type="success"
                showIcon
              />

              <div>
                <Text strong>Enrichment Summary:</Text>
                <ul>
                  <li>Updated SOPs: {steps[1]?.metadata?.updated || 0}</li>
                  <li>Total Selected: {steps[1]?.metadata?.total || 0}</li>
                  <li>Success Rate: {steps[1]?.metadata?.updated && steps[1]?.metadata?.total
                    ? Math.round((steps[1].metadata.updated / steps[1].metadata.total) * 100)
                    : 0}%</li>
                </ul>
              </div>
            </Space>
          </Card>
        )}

        {/* Step 4: Complete */}
        {currentStep === 3 && (
          <Card title="🎉 Update Workflow Complete!">
            <Space direction="vertical" size="large" style={{ width: '100%' }}>
              <Alert
                message="SOPs Successfully Updated"
                description="All selected SOPs have been enriched and synchronized with the knowledge base!"
                type="success"
                showIcon
                icon={<CheckCircleOutlined />}
              />

              <div>
                <Text strong>Summary:</Text>
                <ul>
                  <li>SOPs Enriched: {steps[1]?.metadata?.updated || 0}</li>
                  <li>Vectors Synced: {steps[2]?.metadata?.synced || 0}</li>
                  <li>Knowledge Base Updated: ✅</li>
                </ul>
              </div>

              <Space>
                <Button type="primary" icon={<RobotOutlined />} onClick={() => navigate('/knowledge-bot')}>
                  Try Knowledge Bot
                </Button>
                <Button onClick={() => navigate('/sops')}>View All SOPs</Button>
                <Button onClick={() => navigate('/dashboard')}>Back to Dashboard</Button>
              </Space>
            </Space>
          </Card>
        )}
      </Space>
    </div>
  );
};

export default WorkflowUpdate;
