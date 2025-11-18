import React, { useState, useEffect } from 'react';
import { Card, Table, Button, Space, Typography, Tag, Modal, Form, Input, message, Dropdown, Descriptions, Alert, Select } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import {
  CloudServerOutlined,
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  EyeOutlined,
  MoreOutlined,
  CheckCircleOutlined,
  StopOutlined,
  SwapOutlined,
  CloudOutlined,
  DatabaseOutlined,
  SettingOutlined,
  InfoCircleOutlined,
} from '@ant-design/icons';
import { organizationService } from '../services/organizationService';
import type { Organization, FeatureAvailability } from '../services/organizationService';
import { useAuthStore } from '../store/authStore';

const { Title, Text, Paragraph } = Typography;

// Helper function to get the correct vector store display based on deployment mode
const getVectorStoreDisplay = (org: Organization): { label: string; color: string } => {
  if (org.deployment_mode === 'online' && org.rag_provider === 'gemini') {
    return { label: 'Gemini File Search (Managed)', color: 'blue' };
  } else if (org.deployment_mode === 'online' && org.rag_provider === 'proprietary') {
    return { label: 'Pinecone (Cloud)', color: 'cyan' };
  } else if (org.deployment_mode === 'offline') {
    return { label: 'ChromaDB (Local)', color: 'purple' };
  }
  // Fallback
  return { label: org.vector_store_type || 'Unknown', color: 'default' };
};

// Helper function to get the correct LLM provider display based on deployment mode
const getLLMProviderDisplay = (org: Organization): { label: string; color: string } => {
  if (org.deployment_mode === 'online' && org.rag_provider === 'gemini') {
    return { label: 'Gemini 2.5 Flash', color: 'blue' };
  } else if (org.deployment_mode === 'online' && org.rag_provider === 'proprietary') {
    return { label: 'Claude Sonnet 4.5', color: 'orange' };
  } else if (org.deployment_mode === 'offline') {
    return { label: 'Ollama (Llama 3.2)', color: 'purple' };
  }
  // Fallback
  return { label: org.llm_provider || 'Unknown', color: 'default' };
};

const InstanceManagement: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingInstance, setEditingInstance] = useState<Organization | null>(null);
  const [viewingInstance, setViewingInstance] = useState<Organization | null>(null);
  const [viewDetailsModalVisible, setViewDetailsModalVisible] = useState(false);
  const [featureAvailability, setFeatureAvailability] = useState<FeatureAvailability | null>(null);
  const [form] = Form.useForm();
  const [instances, setInstances] = useState<Organization[]>([]);
  const { selectedInstanceId, setSelectedInstance } = useAuthStore();

  // Watch deployment mode to conditionally show RAG provider options
  const deploymentMode = Form.useWatch('deployment_mode', form);

  // Auto-set RAG provider based on deployment mode
  useEffect(() => {
    if (deploymentMode === 'offline') {
      // Offline mode only supports proprietary
      form.setFieldsValue({ rag_provider: 'proprietary' });
    } else if (deploymentMode === 'online' && form.getFieldValue('rag_provider') === undefined) {
      // Online mode defaults to gemini
      form.setFieldsValue({ rag_provider: 'gemini' });
    }
  }, [deploymentMode, form]);

  // Debug logging
  useEffect(() => {
    console.log('InstanceManagement component mounted');
    console.log('Initial modalVisible:', modalVisible);
  }, []);

  useEffect(() => {
    console.log('modalVisible changed:', modalVisible);
  }, [modalVisible]);

  useEffect(() => {
    loadInstances();
  }, []);

  const loadInstances = async () => {
    setLoading(true);
    console.log('Loading instances...');
    console.log('Token:', localStorage.getItem('spinach_access_token'));
    try {
      const response = await organizationService.listOrganizations();
      console.log('Instances loaded:', response);
      setInstances(response.organizations);
    } catch (error: any) {
      console.error('Failed to load instances:', error);
      console.error('Error response:', error.response);
      message.error(error.response?.data?.detail || 'Failed to load organizations');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateInstance = () => {
    console.log('handleCreateInstance called');
    console.log('Current modalVisible:', modalVisible);
    setEditingInstance(null);
    form.resetFields();
    console.log('About to set modalVisible to true');
    setModalVisible(true);
    console.log('modalVisible state update called');
    // Force a re-render to debug
    console.trace('handleCreateInstance call stack');
  };

  const handleEditInstance = (instance: Organization) => {
    setEditingInstance(instance);
    form.setFieldsValue({ name: instance.name });
    setModalVisible(true);
  };

  const handleDeleteInstance = async (instanceId: number) => {
    console.log('Delete instance clicked:', instanceId);
    try {
      console.log('Deleting instance:', instanceId);
      await organizationService.deleteOrganization(instanceId);
      console.log('Instance deleted successfully');
      message.success('Instance deleted successfully');
      loadInstances();
    } catch (error: any) {
      console.error('Delete instance error:', error);
      message.error(error.response?.data?.detail || 'Failed to delete instance');
    }
  };

  const handleToggleStatus = async (instance: Organization) => {
    try {
      await organizationService.setOrganizationActive(instance.id, !instance.is_active);
      const actionText = !instance.is_active ? 'activated' : 'deactivated';
      message.success(`Instance ${actionText} successfully`);
      loadInstances();
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to update instance status');
    }
  };

  const handleSwitchInstance = (instance: Organization) => {
    setSelectedInstance(instance.id);
    message.success(`Switched to ${instance.name}. All data will now be filtered for this instance.`);
    console.log('Instance context switched to:', instance.id, instance.name);
  };

  const handleViewDetails = async (instance: Organization) => {
    setViewingInstance(instance);
    setViewDetailsModalVisible(true);

    // Fetch feature availability
    try {
      const features = await organizationService.getFeatureAvailability(instance.id);
      setFeatureAvailability(features);
    } catch (error: any) {
      console.error('Failed to load feature availability:', error);
      message.error('Failed to load deployment mode details');
    }
  };

  const getDeploymentModeTag = (org: Organization) => {
    const isOffline = org.deployment_mode === 'offline';
    const isGemini = org.rag_provider === 'gemini';

    if (isOffline) {
      return <Tag icon={<DatabaseOutlined />} color="purple">Offline Mode</Tag>;
    } else if (isGemini) {
      return <Tag icon={<CloudOutlined />} color="blue">Online - Gemini</Tag>;
    } else {
      return <Tag icon={<CloudOutlined />} color="green">Online - Proprietary</Tag>;
    }
  };

  const handleSubmit = async (values: any) => {
    setLoading(true);
    try {
      if (editingInstance) {
        await organizationService.updateOrganization(editingInstance.id, { name: values.name });
        message.success('Instance updated successfully');
      } else {
        await organizationService.createOrganization({
          name: values.name,
          admin_name: values.admin_name,
          admin_email: values.admin_email,
          admin_password: values.admin_password,
          deployment_mode: values.deployment_mode || 'online',
          rag_provider: values.rag_provider || 'gemini',
        });
        message.success('Instance created successfully with deployment mode configured');
      }

      setModalVisible(false);
      form.resetFields();
      loadInstances();
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to save instance');
    } finally {
      setLoading(false);
    }
  };

  const columns: ColumnsType<Organization> = [
    {
      title: 'Instance Name',
      dataIndex: 'name',
      key: 'name',
      render: (name: string, record: Organization) => (
        <Space direction="vertical" size={0}>
          <Text strong>{name}</Text>
          <Text type="secondary" style={{ fontSize: '12px' }}>
            ID: {record.id}
          </Text>
        </Space>
      ),
    },
    {
      title: 'Admin',
      key: 'admin',
      render: (_: any, record: Organization) => (
        <Space direction="vertical" size={0}>
          <Text>{record.admin_name || 'N/A'}</Text>
          <Text type="secondary" style={{ fontSize: '12px' }}>
            {record.admin_email || 'N/A'}
          </Text>
        </Space>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (isActive: boolean) => (
        <Tag color={isActive ? 'success' : 'default'} icon={isActive ? <CheckCircleOutlined /> : <StopOutlined />}>
          {isActive ? 'ACTIVE' : 'INACTIVE'}
        </Tag>
      ),
    },
    {
      title: 'Deployment Mode',
      key: 'deployment_mode',
      render: (_: any, record: Organization) => getDeploymentModeTag(record),
    },
    {
      title: 'SOPs',
      dataIndex: 'sop_count',
      key: 'sop_count',
      align: 'center',
      render: (count) => count || 0,
    },
    {
      title: 'Users',
      dataIndex: 'user_count',
      key: 'user_count',
      align: 'center',
      render: (count) => count || 0,
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: Organization) => (
        <Dropdown
          menu={{
            items: [
              {
                key: 'switch',
                icon: <SwapOutlined />,
                label: 'Switch to This Instance',
                onClick: () => handleSwitchInstance(record),
              },
              {
                key: 'view',
                icon: <EyeOutlined />,
                label: 'View Deployment Details',
                onClick: () => handleViewDetails(record),
              },
              {
                key: 'edit',
                icon: <EditOutlined />,
                label: 'Edit',
                onClick: () => handleEditInstance(record),
              },
              {
                key: 'toggle',
                icon: record.is_active ? <StopOutlined /> : <CheckCircleOutlined />,
                label: record.is_active ? 'Deactivate' : 'Activate',
                onClick: () => handleToggleStatus(record),
              },
              {
                type: 'divider',
              },
              {
                key: 'delete',
                icon: <DeleteOutlined />,
                label: 'Delete',
                danger: true,
                onClick: (e) => {
                  e?.domEvent?.stopPropagation();
                  console.log('Delete instance clicked:', record.id);
                  handleDeleteInstance(record.id);
                },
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

  return (
    <div style={{ padding: '24px', height: '100%', overflowY: 'auto' }}>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <Title level={2}>
              <CloudServerOutlined /> Instance & Admin Management
            </Title>
            <Paragraph type="secondary">
              Manage client instances and their administrators. Each instance has isolated data and settings.
            </Paragraph>
            {selectedInstanceId && (
              <Tag color="blue" icon={<SwapOutlined />} style={{ marginTop: 8 }}>
                Current Context: {instances.find(i => i.id === selectedInstanceId)?.name || 'Loading...'}
              </Tag>
            )}
          </div>
          <Space direction="vertical" align="end">
            <Button
              type="primary"
              icon={<PlusOutlined />}
              size="large"
              onClick={handleCreateInstance}
            >
              Create New Instance
            </Button>
            {selectedInstanceId && (
              <Button
                type="default"
                size="small"
                onClick={() => {
                  setSelectedInstance(null);
                  message.info('Cleared instance context. Now viewing all instances.');
                }}
              >
                Clear Instance Filter
              </Button>
            )}
          </Space>
        </div>

        <Card>
          <Table
            columns={columns}
            dataSource={instances}
            loading={loading}
            rowKey="id"
            pagination={{
              pageSize: 10,
              showSizeChanger: true,
              showTotal: (total) => `Total ${total} instances`,
            }}
          />
        </Card>

        {/* Information Card */}
        <Card title="Multi-Tenancy & Deployment Information" type="inner">
          <Space direction="vertical" size="middle" style={{ width: '100%' }}>
            <div>
              <Title level={5}>Multi-Tenancy</Title>
              <Space direction="vertical">
                <Text>
                  <strong>Instance Isolation:</strong> Each instance has completely isolated data. Users from one instance cannot see or access data from another instance.
                </Text>
                <Text>
                  <strong>Instance Context:</strong> As a Super Admin, you can switch between instances to view and manage their data.
                </Text>
                <Text>
                  <strong>Admin Management:</strong> Each instance has one primary admin who can create and manage users within their instance.
                </Text>
                <Text>
                  <strong>Status:</strong> Inactive instances prevent all users (including admins) from accessing the system.
                </Text>
              </Space>
            </div>

            <div>
              <Title level={5}>Deployment Modes</Title>
              <Space direction="vertical">
                <Text>
                  <strong><CloudOutlined /> Online - Gemini:</strong> Fully managed by Google Cloud. Create and ingest SOPs only (no update support). Uses Gemini File Search and Gemini 2.5 Flash.
                </Text>
                <Text>
                  <strong><CloudOutlined /> Online - Proprietary:</strong> Full CRUD support. Uses Pinecone vector storage (cloud) and Claude Sonnet 4.5 AI.
                </Text>
                <Text>
                  <strong><DatabaseOutlined /> Offline Mode:</strong> Full CRUD support with local ChromaDB storage. Designed for Ollama (Llama 3.2), currently using Mock LLM temporarily.
                </Text>
              </Space>
            </div>
          </Space>
        </Card>
      </Space>

      {/* Create/Edit Modal */}
      <Modal
        title={editingInstance ? 'Edit Instance' : 'Create New Instance'}
        open={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          form.resetFields();
        }}
        footer={null}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
        >
          <Form.Item
            name="name"
            label="Instance Name"
            rules={[
              { required: true, message: 'Instance name is required' },
              { min: 2, message: 'Name must be at least 2 characters' },
            ]}
          >
            <Input placeholder="e.g., Acme Corporation" />
          </Form.Item>

          {!editingInstance && (
            <>
              <Form.Item
                name="deployment_mode"
                label="Deployment Mode"
                initialValue="online"
                rules={[{ required: true, message: 'Please select deployment mode' }]}
              >
                <Select placeholder="Select deployment mode">
                  <Select.Option value="online">
                    <Space>
                      <CloudOutlined />
                      Online (Requires Internet)
                    </Space>
                  </Select.Option>
                  <Select.Option value="offline">
                    <Space>
                      <DatabaseOutlined />
                      Offline (Local Storage)
                    </Space>
                  </Select.Option>
                </Select>
              </Form.Item>

              <Form.Item
                name="rag_provider"
                label="RAG Provider"
                initialValue={deploymentMode === 'offline' ? 'proprietary' : 'gemini'}
                rules={[{ required: true, message: 'Please select RAG provider' }]}
              >
                <Select
                  placeholder="Select RAG provider"
                  value={deploymentMode === 'offline' ? 'proprietary' : undefined}
                >
                  {deploymentMode === 'online' && (
                    <Select.Option value="gemini">Google Gemini (Managed, No Updates)</Select.Option>
                  )}
                  <Select.Option value="proprietary">Proprietary (Full CRUD)</Select.Option>
                </Select>
              </Form.Item>

              <Form.Item
                name="admin_name"
                label="Admin Name"
                rules={[
                  { required: true, message: 'Admin name is required' },
                ]}
              >
                <Input placeholder="e.g., John Doe" />
              </Form.Item>

              <Form.Item
                name="admin_email"
                label="Admin Email"
                rules={[
                  { required: true, message: 'Admin email is required' },
                  { type: 'email', message: 'Please enter a valid email' },
                ]}
              >
                <Input placeholder="admin@example.com" />
              </Form.Item>

              <Form.Item
                name="admin_password"
                label="Admin Password"
                rules={[
                  { required: true, message: 'Password is required' },
                  { min: 8, message: 'Password must be at least 8 characters' },
                ]}
              >
                <Input.Password placeholder="Min 8 characters" />
              </Form.Item>
            </>
          )}

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                {editingInstance ? 'Update Instance' : 'Create Instance'}
              </Button>
              <Button onClick={() => {
                setModalVisible(false);
                form.resetFields();
              }}>
                Cancel
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* Deployment Details Modal */}
      <Modal
        title={
          <Space>
            <SettingOutlined />
            <span>Deployment Mode Details</span>
          </Space>
        }
        open={viewDetailsModalVisible}
        onCancel={() => {
          setViewDetailsModalVisible(false);
          setViewingInstance(null);
          setFeatureAvailability(null);
        }}
        footer={[
          <Button key="close" type="primary" onClick={() => {
            setViewDetailsModalVisible(false);
            setViewingInstance(null);
            setFeatureAvailability(null);
          }}>
            Close
          </Button>
        ]}
        width={700}
      >
        {viewingInstance && (
          <Space direction="vertical" size="large" style={{ width: '100%' }}>
            <div>
              <Title level={4}>{viewingInstance.name}</Title>
              <Text type="secondary">Organization ID: {viewingInstance.id}</Text>
            </div>

            <Descriptions bordered column={1}>
              <Descriptions.Item label="Deployment Mode">
                {getDeploymentModeTag(viewingInstance)}
              </Descriptions.Item>
              <Descriptions.Item label="RAG Provider">
                <Tag color={viewingInstance.rag_provider === 'gemini' ? 'blue' : 'green'}>
                  {viewingInstance.rag_provider === 'gemini' ? 'Google Gemini' : 'Proprietary'}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="Vector Store">
                <Tag color={getVectorStoreDisplay(viewingInstance).color}>
                  {getVectorStoreDisplay(viewingInstance).label}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="LLM Provider">
                <Tag color={getLLMProviderDisplay(viewingInstance).color}>
                  {getLLMProviderDisplay(viewingInstance).label}
                </Tag>
              </Descriptions.Item>
            </Descriptions>

            {featureAvailability && (
              <>
                <div>
                  <Title level={5}>
                    <InfoCircleOutlined /> Feature Availability
                  </Title>
                  <Paragraph type="secondary">
                    {featureAvailability.mode_description}
                  </Paragraph>
                </div>

                {viewingInstance.deployment_mode === 'offline' && viewingInstance.llm_provider === 'ollama' &&
                 featureAvailability.llm_name.includes('Mock LLM') && (
                  <Alert
                    message="Offline Mode - Temporary Mock LLM"
                    description={
                      <Space direction="vertical" size="small">
                        <Text>
                          This organization is configured for offline mode but is currently using a Mock LLM
                          (keyword-based responses) instead of Ollama.
                        </Text>
                        <Text strong>What works now:</Text>
                        <ul style={{ marginBottom: 0, marginTop: 4 }}>
                          <li>ChromaDB vector storage (fully operational)</li>
                          <li>SOP create, ingest, and update operations</li>
                          <li>Vector search and retrieval</li>
                        </ul>
                        <Text strong style={{ marginTop: 8, display: 'block' }}>What needs Ollama:</Text>
                        <ul style={{ marginBottom: 0, marginTop: 4 }}>
                          <li>AI-powered bot responses (currently using basic keyword matching)</li>
                        </ul>
                        <Text type="warning" style={{ marginTop: 8, display: 'block' }}>
                          Install Ollama with admin access to enable full offline AI capabilities.
                        </Text>
                      </Space>
                    }
                    type="warning"
                    showIcon
                    style={{ marginTop: 16 }}
                  />
                )}

                <Descriptions bordered column={2} size="small">
                  <Descriptions.Item label="Create SOPs">
                    {featureAvailability.can_create ?
                      <Tag color="success" icon={<CheckCircleOutlined />}>Available</Tag> :
                      <Tag color="error" icon={<StopOutlined />}>Not Available</Tag>
                    }
                  </Descriptions.Item>
                  <Descriptions.Item label="Ingest SOPs">
                    {featureAvailability.can_ingest ?
                      <Tag color="success" icon={<CheckCircleOutlined />}>Available</Tag> :
                      <Tag color="error" icon={<StopOutlined />}>Not Available</Tag>
                    }
                  </Descriptions.Item>
                  <Descriptions.Item label="Update SOPs">
                    {featureAvailability.can_update ?
                      <Tag color="success" icon={<CheckCircleOutlined />}>Available</Tag> :
                      <Tag color="warning" icon={<InfoCircleOutlined />}>Not Available</Tag>
                    }
                  </Descriptions.Item>
                  <Descriptions.Item label="Query Bot">
                    {featureAvailability.can_query ?
                      <Tag color="success" icon={<CheckCircleOutlined />}>Available</Tag> :
                      <Tag color="error" icon={<StopOutlined />}>Not Available</Tag>
                    }
                  </Descriptions.Item>
                  <Descriptions.Item label="Offline Support">
                    {featureAvailability.supports_offline ?
                      <Tag color="purple" icon={<CheckCircleOutlined />}>Yes</Tag> :
                      <Tag color="default">Requires Internet</Tag>
                    }
                  </Descriptions.Item>
                  <Descriptions.Item label="LLM">
                    <Text code>{featureAvailability.llm_name}</Text>
                  </Descriptions.Item>
                  <Descriptions.Item label="Vector Store" span={2}>
                    <Text code>{featureAvailability.vector_store_name}</Text>
                  </Descriptions.Item>
                </Descriptions>
              </>
            )}

            {!featureAvailability && (
              <div style={{ textAlign: 'center', padding: '20px' }}>
                <Text type="secondary">Loading feature availability...</Text>
              </div>
            )}
          </Space>
        )}
      </Modal>
    </div>
  );
};

export default InstanceManagement;
