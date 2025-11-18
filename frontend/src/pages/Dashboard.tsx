import React, { useEffect, useState } from 'react';
import { Card, Row, Col, Typography, Space, Statistic, Button, Tag, Table, message, Dropdown, Modal, Tooltip, Select } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import {
  PlusCircleOutlined,
  EditOutlined,
  CloudUploadOutlined,
  RobotOutlined,
  CheckCircleOutlined,
  RocketOutlined,
  FileTextOutlined,
  EyeOutlined,
  DeleteOutlined,
  MoreOutlined,
  ClockCircleOutlined,
  LockOutlined,
  CloudOutlined,
  DatabaseOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { sopService } from '../services/sopService';
import type { SOPStats, SOP } from '../services/sopService';
import { organizationService, type FeatureAvailability, type Organization } from '../services/organizationService';
import { useAuthStore } from '../store/authStore';

const { Title, Text, Paragraph } = Typography;

const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const { user, selectedInstanceId, setSelectedInstance } = useAuthStore();
  const [stats, setStats] = useState<SOPStats | null>(null);
  const [sops, setSops] = useState<SOP[]>([]);
  const [loading, setLoading] = useState(true);
  const [tableLoading, setTableLoading] = useState(false);
  const [featureAvailability, setFeatureAvailability] = useState<FeatureAvailability | null>(null);
  const [currentOrg, setCurrentOrg] = useState<Organization | null>(null);
  const [mounted, setMounted] = useState(false);
  const [organizations, setOrganizations] = useState<Organization[]>([]);

  useEffect(() => {
    setMounted(true);
    loadStats();
    loadSOPs();
    loadFeatureAvailability();
    if (user?.role === 'super_admin') {
      loadOrganizations();
    }
  }, [selectedInstanceId, user]);

  const loadOrganizations = async () => {
    try {
      const response = await organizationService.listOrganizations();
      setOrganizations(response.organizations);
    } catch (error) {
      console.error('Failed to load organizations:', error);
    }
  };

  const handleInstanceChange = (orgId: number | null) => {
    setSelectedInstance(orgId);
    message.success(orgId ? 'Switched instance context' : 'Viewing all instances');
  };

  const loadFeatureAvailability = async () => {
    if (!user) return;

    try {
      // Use selectedInstanceId for super admin, otherwise use user's organization_id
      const orgId = selectedInstanceId || user.organization_id;
      const features = await organizationService.getFeatureAvailability(orgId);
      setFeatureAvailability(features);

      // Load organization details for deployment mode display
      const orgs = await organizationService.listOrganizations();
      const org = orgs.organizations.find(o => o.id === orgId);
      setCurrentOrg(org || null);
    } catch (error) {
      console.error('Failed to load feature availability:', error);
    }
  };

  const loadStats = async () => {
    try {
      const data = await sopService.getStats();
      setStats(data);
    } catch (error) {
      console.error('Failed to load stats:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadSOPs = async () => {
    setTableLoading(true);
    try {
      const response = await sopService.listSOPs({
        skip: 0,
        limit: 10,
      });
      setSops(response.sops);
    } catch (error: any) {
      message.error('Failed to load SOPs');
    } finally {
      setTableLoading(false);
    }
  };

  const handleDelete = async (sopId: number) => {
    try {
      await sopService.deleteSOP(sopId);
      message.success('SOP deleted successfully');
      loadSOPs();
      loadStats();
    } catch (error: any) {
      message.error('Failed to delete SOP');
    }
  };

  const handleWorkflowClick = (workflow: any) => {
    // Check if this is the Update workflow and it's locked
    if (workflow.key === 'update' && featureAvailability && !featureAvailability.can_update) {
      Modal.info({
        title: 'Feature Not Available',
        icon: <LockOutlined style={{ color: '#faad14' }} />,
        content: (
          <div>
            <p>The <strong>Update Existing SOPs</strong> workflow is not available in your current deployment mode.</p>
            <p>Your organization is using: <Tag color="blue">{featureAvailability.mode_description.split('.')[0]}</Tag></p>
            <p style={{ marginTop: 16 }}>
              <strong>To unlock this feature:</strong>
            </p>
            <ul>
              <li>Consider upgrading to our <strong>Online Proprietary</strong> mode</li>
              <li>Get access to full CRUD operations with Pinecone vector storage and Claude AI</li>
              <li>Contact your administrator for deployment mode changes</li>
            </ul>
          </div>
        ),
        okText: 'Got it',
        width: 600,
      });
      return;
    }
    navigate(workflow.route);
  };

  const getDeploymentModeTag = (org: Organization | null) => {
    if (!org) return null;

    if (org.deployment_mode === 'online' && org.rag_provider === 'gemini') {
      return <Tag color="blue" icon={<CloudOutlined />}>Online - Gemini</Tag>;
    } else if (org.deployment_mode === 'online' && org.rag_provider === 'proprietary') {
      return <Tag color="green" icon={<CloudOutlined />}>Online - Proprietary</Tag>;
    } else if (org.deployment_mode === 'offline') {
      return <Tag color="purple" icon={<DatabaseOutlined />}>Offline</Tag>;
    }
    return null;
  };

  const getStatusTag = (status: string) => {
    const statusConfig: Record<string, { color: string; icon: React.ReactNode }> = {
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

  const columns: ColumnsType<SOP> = [
    {
      title: 'Title',
      dataIndex: 'title',
      key: 'title',
      render: (title: string, record: SOP) => (
        <Space direction="vertical" size={0}>
          <Text strong>{title}</Text>
          {record.description && (
            <Text type="secondary" style={{ fontSize: '12px' }}>
              {record.description.substring(0, 60)}
              {record.description.length > 60 ? '...' : ''}
            </Text>
          )}
        </Space>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => getStatusTag(status),
    },
    {
      title: 'Deployment Mode',
      key: 'deployment_mode',
      render: () => getDeploymentModeTag(currentOrg),
    },
    {
      title: 'Published to RAG',
      dataIndex: 'is_published_to_rag',
      key: 'is_published_to_rag',
      render: (isPublished: boolean) => (
        <Tag color={isPublished ? 'success' : 'default'} icon={isPublished ? <CloudUploadOutlined /> : undefined}>
          {isPublished ? 'Published' : 'Not Published'}
        </Tag>
      ),
    },
    {
      title: 'Quality',
      dataIndex: 'quality_score',
      key: 'quality_score',
      render: (score: number | null) =>
        score ? (
          <Tag color={score >= 90 ? 'success' : score >= 70 ? 'warning' : 'error'}>{score}%</Tag>
        ) : (
          <Text type="secondary">-</Text>
        ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: SOP) => (
        <Dropdown
          menu={{
            items: [
              {
                key: 'view',
                icon: <EyeOutlined />,
                label: 'View',
                onClick: () => navigate(`/sops/${record.id}`),
              },
              {
                key: 'edit',
                icon: <EditOutlined />,
                label: 'Edit',
                onClick: () => navigate(`/sops/${record.id}/edit`),
              },
              {
                type: 'divider',
              },
              {
                key: 'delete',
                icon: <DeleteOutlined />,
                label: 'Delete',
                danger: true,
                onClick: () => handleDelete(record.id),
              },
            ],
          }}
          trigger={['click']}
        >
          <Button type="text" icon={<MoreOutlined />} />
        </Dropdown>
      ),
    },
  ];

  const workflows = [
    {
      key: 'create',
      title: 'Create SOP from Scratch',
      description: 'Complete AI-powered workflow: Input → Generate → Validate → Publish to RAG → Query',
      icon: <PlusCircleOutlined style={{ fontSize: 48, color: '#1890ff' }} />,
      color: '#e6f7ff',
      borderColor: '#1890ff',
      steps: ['Upload Input', 'AI Generation', 'Quality Validation', 'RAG Ingestion', 'Knowledge Bot Ready'],
      route: '/workflows/create',
      badge: 'Most Popular',
      badgeColor: 'blue',
    },
    {
      key: 'update',
      title: 'Update Existing SOPs',
      description: 'Intelligent enrichment: Select SOPs → Apply Updates → Auto-sync Vector DB → Instant Query',
      icon: <EditOutlined style={{ fontSize: 48, color: '#52c41a' }} />,
      color: '#f6ffed',
      borderColor: '#52c41a',
      steps: ['Select SOPs', 'AI Enrichment', 'Vector Update', 'Knowledge Bot Synced'],
      route: '/workflows/update',
      badge: 'Smart Update',
      badgeColor: 'green',
    },
    {
      key: 'import',
      title: 'Import Existing SOPs',
      description: 'Quick ingestion: Upload SOPs → Validate → Publish to RAG → Ready to Query',
      icon: <CloudUploadOutlined style={{ fontSize: 48, color: '#722ed1' }} />,
      color: '#f9f0ff',
      borderColor: '#722ed1',
      steps: ['Upload Documents', 'Auto-validate', 'RAG Ingestion', 'Knowledge Bot Ready'],
      route: '/workflows/import',
      badge: 'Fast Track',
      badgeColor: 'purple',
    },
  ];

  return (
    <div style={{ padding: '24px', height: '100%', overflowY: 'auto' }}>
      {/* Header Section */}
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <Title level={2}>
                <RocketOutlined /> Welcome to Second Brain Knowledge Base Management
                <Tag color="red" style={{marginLeft: 16}}>CODE UPDATED V2</Tag>
              </Title>
            </div>
            {user?.role === 'super_admin' && (
              <div style={{ minWidth: 250 }}>
                <Space direction="vertical" size={4} style={{ width: '100%' }}>
                  <Text type="secondary" style={{ fontSize: 12 }}>Instance Context:</Text>
                  <Select
                    placeholder="Select Instance"
                    style={{ width: '100%' }}
                    value={selectedInstanceId}
                    onChange={handleInstanceChange}
                    allowClear
                    options={[
                      { label: 'All Instances', value: null },
                      ...organizations.map(org => ({
                        label: `${org.name} (${org.deployment_mode}-${org.rag_provider})`,
                        value: org.id,
                      }))
                    ]}
                  />
                </Space>
              </div>
            )}
          </div>
          <Paragraph type="secondary" style={{ fontSize: 16 }}>
            Choose your workflow to get started. Each workflow is optimized for different organizational needs.
          </Paragraph>
        </div>

        {/* Stats Overview */}
        {stats && (
          <Card>
            <Row gutter={24}>
              <Col span={6}>
                <Statistic
                  title="Total SOPs"
                  value={stats.total_sops}
                  prefix={<FileTextOutlined />}
                  loading={loading}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="Published to RAG"
                  value={stats.published_to_rag}
                  prefix={<CloudUploadOutlined />}
                  valueStyle={{ color: '#1890ff' }}
                  loading={loading}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="Average Quality"
                  value={stats.avg_quality_score}
                  suffix="%"
                  precision={0}
                  prefix={<CheckCircleOutlined />}
                  valueStyle={{ color: stats.avg_quality_score >= 90 ? '#52c41a' : '#faad14' }}
                  loading={loading}
                />
              </Col>
              <Col span={6}>
                <Statistic
                  title="Draft SOPs"
                  value={stats.draft}
                  prefix={<EditOutlined />}
                  valueStyle={{ color: '#faad14' }}
                  loading={loading}
                />
              </Col>
            </Row>
          </Card>
        )}

        {/* Workflow Selection Cards */}
        <div>
          <Title level={3}>Choose Your Workflow</Title>
          <Row gutter={[24, 24]}>
            {workflows.map((workflow) => {
              const isLocked = mounted && workflow.key === 'update' && featureAvailability !== null && featureAvailability.can_update === false;
              return (
                <Col xs={24} lg={8} key={workflow.key}>
                  <Tooltip
                    title={isLocked ? 'Upgrade to Proprietary mode to unlock this feature' : ''}
                    placement="top"
                  >
                    <Card
                      hoverable={false}
                      style={{
                        height: '100%',
                        borderColor: workflow.borderColor,
                        borderWidth: 2,
                        backgroundColor: workflow.color,
                        opacity: isLocked ? 0.6 : 1,
                        cursor: 'default',
                        position: 'relative',
                      }}
                    >
                      {isLocked && (
                        <div style={{
                          position: 'absolute',
                          top: 16,
                          right: 16,
                          zIndex: 10,
                        }}>
                          <LockOutlined style={{ fontSize: 24, color: '#faad14' }} />
                        </div>
                      )}
                      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
                        {/* Icon and Badge */}
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                          {workflow.icon}
                          <Tag color={workflow.badgeColor}>{workflow.badge}</Tag>
                        </div>

                        {/* Title */}
                        <Title level={4} style={{ margin: 0 }}>
                          {workflow.title}
                          {isLocked && <LockOutlined style={{ marginLeft: 8, fontSize: 16, color: '#faad14' }} />}
                        </Title>

                    {/* Description */}
                    <Paragraph type="secondary" style={{ marginBottom: 16 }}>
                      {workflow.description}
                    </Paragraph>

                    {/* Steps */}
                    <div>
                      <Text strong style={{ fontSize: 12, color: '#8c8c8c' }}>
                        WORKFLOW STEPS:
                      </Text>
                      <div style={{ marginTop: 8 }}>
                        {workflow.steps.map((step, idx) => (
                          <div key={idx} style={{ marginBottom: 4 }}>
                            <Text style={{ fontSize: 13 }}>
                              <CheckCircleOutlined style={{ color: workflow.borderColor, marginRight: 8 }} />
                              {step}
                            </Text>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* CTA Button */}
                    <Button
                      type="primary"
                      size="large"
                      block
                      disabled={isLocked}
                      style={{
                        marginTop: 16,
                        backgroundColor: isLocked ? '#d9d9d9' : workflow.borderColor,
                        borderColor: isLocked ? '#d9d9d9' : workflow.borderColor,
                      }}
                      onClick={() => handleWorkflowClick(workflow)}
                    >
                      {isLocked ? 'Locked - Upgrade Required' : 'Start Workflow'}
                    </Button>
                  </Space>
                </Card>
              </Tooltip>
            </Col>
          );
        })}
          </Row>
        </div>

        {/* Recent SOPs Table */}
        <Card
          title={
            <Space>
              <FileTextOutlined />
              <Text strong>Recent SOPs</Text>
            </Space>
          }
          extra={
            <Button type="link" onClick={() => navigate('/sops')}>
              View All
            </Button>
          }
        >
          <Table
            columns={columns}
            dataSource={sops}
            loading={tableLoading}
            rowKey="id"
            pagination={false}
            scroll={{ x: 800 }}
            onRow={(record) => ({
              onClick: (event) => {
                // Don't trigger row click if clicking on actions dropdown or its button
                const target = event.target as HTMLElement;
                if (target.closest('.ant-dropdown-trigger') || target.closest('.ant-dropdown-menu')) {
                  return;
                }
                navigate(`/sops/${record.id}`);
              },
              style: { cursor: 'pointer' },
            })}
          />
        </Card>

        {/* Quick Actions */}
        <Card title="Quick Actions">
          <Row gutter={16}>
            <Col span={6}>
              <Button
                type="dashed"
                block
                icon={<FileTextOutlined />}
                onClick={() => navigate('/sops')}
              >
                View All SOPs
              </Button>
            </Col>
            <Col span={6}>
              <Button
                type="dashed"
                block
                icon={<RobotOutlined />}
                onClick={() => navigate('/knowledge-bot')}
              >
                Knowledge Bot
              </Button>
            </Col>
            <Col span={6}>
              <Button
                type="dashed"
                block
                icon={<CloudUploadOutlined />}
                onClick={() => navigate('/sops?filter=not_published')}
              >
                Unpublished SOPs
              </Button>
            </Col>
            <Col span={6}>
              <Button
                type="dashed"
                block
                icon={<EditOutlined />}
                onClick={() => navigate('/sops?filter=draft')}
              >
                Draft SOPs
              </Button>
            </Col>
          </Row>
        </Card>
      </Space>
    </div>
  );
};

export default Dashboard;
