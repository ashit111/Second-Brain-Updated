import React, { useEffect, useState } from 'react';
import {
  Layout,
  Card,
  Table,
  Button,
  Input,
  Space,
  Tag,
  Dropdown,
  Modal,
  message,
  Statistic,
  Row,
  Col,
  Typography,
  Select,
} from 'antd';
import {
  PlusOutlined,
  SearchOutlined,
  EditOutlined,
  DeleteOutlined,
  EyeOutlined,
  MoreOutlined,
  FileTextOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CloudUploadOutlined,
  CloudOutlined,
  DatabaseOutlined,
} from '@ant-design/icons';
import type { ColumnsType, TablePaginationConfig } from 'antd/es/table';
import { useNavigate } from 'react-router-dom';
import { sopService } from '../services/sopService';
import type { SOP, SOPStats } from '../services/sopService';
import { useAuthStore } from '../store/authStore';

const { Header, Content } = Layout;
const { Title, Text } = Typography;
const { Search } = Input;

const SOPList: React.FC = () => {
  const navigate = useNavigate();
  const logout = useAuthStore((state) => state.logout);
  const user = useAuthStore((state) => state.user);
  const selectedInstanceId = useAuthStore((state) => state.selectedInstanceId);

  const [sops, setSops] = useState<SOP[]>([]);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<SOPStats | null>(null);
  const [pagination, setPagination] = useState({
    current: 1,
    pageSize: 10,
    total: 0,
  });
  const [searchText, setSearchText] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined);

  useEffect(() => {
    loadSOPs();
    loadStats();
  }, [pagination.current, pagination.pageSize, searchText, statusFilter, selectedInstanceId]);

  const loadSOPs = async () => {
    setLoading(true);
    try {
      const response = await sopService.listSOPs({
        skip: (pagination.current - 1) * pagination.pageSize,
        limit: pagination.pageSize,
        search: searchText || undefined,
        status: statusFilter,
      });
      setSops(response.sops);
      setPagination((prev) => ({
        ...prev,
        total: response.total,
      }));
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to load SOPs');
    } finally {
      setLoading(false);
    }
  };

  const loadStats = async () => {
    try {
      const statsData = await sopService.getStats();
      setStats(statsData);
    } catch (error: any) {
      console.error('Failed to load stats:', error);
    }
  };

  const handleDelete = async (sopId: number, title: string) => {
    console.log('Delete clicked for SOP:', sopId, title);
    try {
      console.log('Deleting SOP:', sopId);
      await sopService.deleteSOP(sopId);
      console.log('SOP deleted successfully');
      message.success('SOP deleted successfully');
      loadSOPs();
      loadStats();
    } catch (error: any) {
      console.error('Delete error:', error);
      message.error(error.response?.data?.detail || 'Failed to delete SOP');
    }
  };

  const handleTableChange = (newPagination: TablePaginationConfig) => {
    setPagination({
      current: newPagination.current || 1,
      pageSize: newPagination.pageSize || 10,
      total: pagination.total,
    });
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getStatusTag = (status: string) => {
    const statusConfig: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
      draft: { color: 'default', icon: <ClockCircleOutlined />, label: 'Draft' },
      published: { color: 'success', icon: <CheckCircleOutlined />, label: 'Published' },
      archived: { color: 'warning', icon: <FileTextOutlined />, label: 'Archived' },
    };

    const config = statusConfig[status] || { ...statusConfig.draft, label: status.charAt(0).toUpperCase() + status.slice(1) };
    return (
      <Tag color={config.color} icon={config.icon}>
        {config.label}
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
      title: 'Instance Name',
      dataIndex: 'organization_name',
      key: 'organization_name',
      width: 150,
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 120,
      render: (status: string) => getStatusTag(status),
    },
    {
      title: 'Deployment Mode',
      key: 'deployment_mode',
      width: 180,
      render: (_: any, record: SOP) => {
        if (!record.deployment_mode || !record.rag_provider) return null;

        if (record.deployment_mode === 'online' && record.rag_provider === 'gemini') {
          return <Tag color="blue" icon={<CloudOutlined />}>Online - Gemini</Tag>;
        } else if (record.deployment_mode === 'online' && record.rag_provider === 'proprietary') {
          return <Tag color="green" icon={<CloudOutlined />}>Online - Proprietary</Tag>;
        } else if (record.deployment_mode === 'offline') {
          return <Tag color="purple" icon={<DatabaseOutlined />}>Offline</Tag>;
        }
        return null;
      },
    },
    {
      title: 'Quality',
      dataIndex: 'quality_score',
      key: 'quality_score',
      width: 100,
      render: (score: number | null) =>
        score ? (
          <Tag color={score >= 0.9 ? 'success' : score >= 0.8 ? 'warning' : 'error'}>
            {(score * 100).toFixed(0)}%
          </Tag>
        ) : (
          <Tag>N/A</Tag>
        ),
    },
    {
      title: 'Published to RAG',
      dataIndex: 'is_published_to_rag',
      key: 'is_published_to_rag',
      width: 150,
      render: (published: boolean) =>
        published ? (
          <Tag color="success" icon={<CheckCircleOutlined />}>
            Yes
          </Tag>
        ) : (
          <Tag color="default">
            No
          </Tag>
        ),
    },
    {
      title: 'Word Count',
      dataIndex: 'word_count',
      key: 'word_count',
      width: 100,
      render: (count: number | null) => count?.toLocaleString() || 'N/A',
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 120,
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 100,
      render: (_, record: SOP) => (
        <Dropdown
          menu={{
            items: [
              {
                key: 'view',
                label: 'View',
                icon: <EyeOutlined />,
                onClick: (e) => {
                  e?.domEvent?.stopPropagation();
                  navigate(`/sops/${record.id}`);
                },
              },
              {
                key: 'edit',
                label: 'Edit',
                icon: <EditOutlined />,
                onClick: (e) => {
                  e?.domEvent?.stopPropagation();
                  navigate(`/sops/${record.id}/edit`);
                },
              },
              {
                type: 'divider',
              },
              {
                key: 'delete',
                label: 'Delete',
                icon: <DeleteOutlined />,
                danger: true,
                onClick: (e) => {
                  e?.domEvent?.stopPropagation();
                  handleDelete(record.id, record.title);
                },
              },
            ],
          }}
          trigger={['click']}
        >
          <Button icon={<MoreOutlined />} />
        </Dropdown>
      ),
    },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          background: '#fff',
          padding: '0 24px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
        }}
      >
        <Title level={3} style={{ margin: 0 }}>
          Knowledge Base Management
        </Title>
        <Space>
          <Text>{user?.full_name}</Text>
          <Button onClick={handleLogout}>Logout</Button>
        </Space>
      </Header>

      <Content style={{ padding: '24px' }}>
        {/* Statistics Cards */}
        {stats && (
          <Row gutter={16} style={{ marginBottom: 24 }}>
            <Col span={4}>
              <Card>
                <Statistic
                  title="Total SOPs"
                  value={stats.total_sops}
                  prefix={<FileTextOutlined />}
                />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic
                  title="Draft"
                  value={stats.draft}
                  prefix={<ClockCircleOutlined />}
                  valueStyle={{ color: '#8c8c8c' }}
                />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic
                  title="Published"
                  value={stats.published}
                  prefix={<CheckCircleOutlined />}
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic
                  title="In RAG"
                  value={stats.published_to_rag}
                  prefix={<CloudUploadOutlined />}
                  valueStyle={{ color: '#1890ff' }}
                />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic
                  title="Avg Quality"
                  value={stats.avg_quality_score}
                  suffix="%"
                  precision={0}
                  valueStyle={{
                    color: stats.avg_quality_score >= 90 ? '#52c41a' : '#faad14',
                  }}
                />
              </Card>
            </Col>
            <Col span={4}>
              <Card>
                <Statistic
                  title="Archived"
                  value={stats.archived}
                  valueStyle={{ color: '#faad14' }}
                />
              </Card>
            </Col>
          </Row>
        )}

        {/* Main Content Card */}
        <Card>
          <Space
            direction="vertical"
            size="large"
            style={{ width: '100%' }}
          >
            {/* Header Actions */}
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
              }}
            >
              <Title level={4} style={{ margin: 0 }}>
                Standard Operating Procedures
              </Title>
              <Space>
                <Select
                  placeholder="All Status"
                  allowClear
                  style={{ width: 150 }}
                  onChange={(value) => setStatusFilter(value)}
                  value={statusFilter}
                  options={[
                    { label: 'Draft', value: 'draft' },
                    { label: 'Published', value: 'published' },
                    { label: 'Archived', value: 'archived' },
                  ]}
                />
                <Search
                  placeholder="Search SOPs..."
                  allowClear
                  prefix={<SearchOutlined />}
                  style={{ width: 300 }}
                  onSearch={setSearchText}
                  onChange={(e) => {
                    if (!e.target.value) {
                      setSearchText('');
                    }
                  }}
                />
                <Button
                  type="primary"
                  icon={<PlusOutlined />}
                  onClick={() => navigate('/sops/create')}
                >
                  Create SOP
                </Button>
              </Space>
            </div>

            {/* SOPs Table */}
            <Table
              columns={columns}
              dataSource={sops}
              loading={loading}
              rowKey="id"
              pagination={{
                ...pagination,
                showSizeChanger: true,
                showTotal: (total) => `Total ${total} SOPs`,
              }}
              onChange={handleTableChange}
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
          </Space>
        </Card>
      </Content>
    </Layout>
  );
};

export default SOPList;
