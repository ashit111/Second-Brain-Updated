import React, { useState, useEffect } from 'react';
import {
  Card,
  Button,
  Table,
  Modal,
  Form,
  Input,
  message,
  Space,
  Tag,
  Typography,
  Popconfirm,
  Upload,
  Select,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import type { UploadFile } from 'antd/es/upload/interface';
import {
  UserAddOutlined,
  DeleteOutlined,
  StopOutlined,
  CheckCircleOutlined,
  TeamOutlined,
  UploadOutlined,
} from '@ant-design/icons';
import { useAuthStore } from '../store/authStore';
import { userManagementService } from '../services/userManagementService';
import type { User, CreateUserRequest } from '../services/userManagementService';
import { organizationService, type Organization } from '../services/organizationService';

const { Title, Text } = Typography;

const UserManagement: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [bulkUploadModalVisible, setBulkUploadModalVisible] = useState(false);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [form] = Form.useForm();
  const user = useAuthStore((state) => state.user);
  const isSuperAdmin = user?.role === 'super_admin';
  const isAdmin = user?.role === 'admin' || isSuperAdmin;

  useEffect(() => {
    loadUsers();
    if (isSuperAdmin) {
      loadOrganizations();
    }
  }, [isSuperAdmin]);

  const loadOrganizations = async () => {
    try {
      const response = await organizationService.listOrganizations();
      setOrganizations(response.organizations);
    } catch (error: any) {
      console.error('Failed to load organizations:', error);
      message.error('Failed to load organizations');
    }
  };

  const loadUsers = async () => {
    if (!user) return;

    setLoading(true);
    try {
      const response = await userManagementService.listUsers(user.access_token);
      // Filter to show only regular users (not admins or super_admins)
      const regularUsers = response.users.filter((u) => u.role === 'user');
      setUsers(regularUsers);
    } catch (error: any) {
      message.error('Failed to load users: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const handleCreateUser = async (values: any) => {
    if (!user) return;

    setLoading(true);
    try {
      const data: CreateUserRequest = {
        email: values.email,
        password: values.password,
        full_name: values.full_name,
        mobile_number: values.mobile_number,
      };

      // Super admin can specify organization_id
      const orgId = isSuperAdmin ? values.organization_id : undefined;

      await userManagementService.createUser(user.access_token, data, orgId);
      message.success('User created successfully');
      setModalVisible(false);
      form.resetFields();
      loadUsers();
    } catch (error: any) {
      message.error('Failed to create user: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const handleBulkUpload = async () => {
    if (!user) return;
    if (fileList.length === 0) {
      message.error('Please select a file to upload');
      return;
    }

    // For super admin, check if organization is selected
    if (isSuperAdmin && !user.organization_id) {
      message.error('Please select an organization first');
      return;
    }

    setUploadLoading(true);
    try {
      const file = fileList[0].originFileObj as File;
      const orgId = isSuperAdmin ? user.organization_id : undefined;

      const result = await userManagementService.bulkUploadUsers(user.access_token, file, orgId);

      message.success(result.message);

      if (result.errors && result.errors.length > 0) {
        Modal.warning({
          title: 'Upload completed with errors',
          content: (
            <div>
              <p>{result.message}</p>
              <p style={{ marginTop: 16, fontWeight: 'bold' }}>Errors:</p>
              <ul style={{ maxHeight: 300, overflow: 'auto' }}>
                {result.errors.map((err: any, idx: number) => (
                  <li key={idx}>
                    Row {err.row}: {err.error} {err.email ? `(${err.email})` : ''}
                  </li>
                ))}
              </ul>
            </div>
          ),
          width: 600,
        });
      }

      setBulkUploadModalVisible(false);
      setFileList([]);
      loadUsers();
    } catch (error: any) {
      message.error('Failed to upload file: ' + (error.response?.data?.detail || error.message));
    } finally {
      setUploadLoading(false);
    }
  };

  const handleToggleStatus = async (userId: number) => {
    if (!user) return;

    try {
      await userManagementService.toggleUserStatus(user.access_token, userId);
      message.success('User status updated');
      loadUsers();
    } catch (error: any) {
      message.error('Failed to update user: ' + (error.response?.data?.detail || error.message));
    }
  };

  const handleDeleteUser = async (userId: number) => {
    if (!user) return;

    try {
      await userManagementService.deleteUser(user.access_token, userId);
      message.success('User deleted successfully');
      loadUsers();
    } catch (error: any) {
      message.error('Failed to delete user: ' + (error.response?.data?.detail || error.message));
    }
  };

  const columns: ColumnsType<User> = [
    {
      title: 'Name',
      dataIndex: 'full_name',
      key: 'full_name',
    },
    {
      title: 'Email',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: 'Mobile Number',
      dataIndex: 'mobile_number',
      key: 'mobile_number',
      render: (mobile: string) => mobile || <Text type="secondary">-</Text>,
    },
    {
      title: 'Status',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (isActive: boolean) => (
        <Tag color={isActive ? 'success' : 'error'}>
          {isActive ? 'Active' : 'Inactive'}
        </Tag>
      ),
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: any, record: User) => {
        return (
          <Space>
            <Popconfirm
              title={`${record.is_active ? 'Deactivate' : 'Activate'} this user?`}
              onConfirm={() => handleToggleStatus(record.id)}
            >
              <Button
                type="link"
                size="small"
                icon={record.is_active ? <StopOutlined /> : <CheckCircleOutlined />}
              >
                {record.is_active ? 'Deactivate' : 'Activate'}
              </Button>
            </Popconfirm>
            <Popconfirm
              title="Are you sure you want to delete this user?"
              onConfirm={() => handleDeleteUser(record.id)}
            >
              <Button type="link" size="small" danger icon={<DeleteOutlined />}>
                Delete
              </Button>
            </Popconfirm>
          </Space>
        );
      },
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card>
        <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <Title level={3} style={{ margin: 0, marginBottom: 8 }}>
              <TeamOutlined /> User Management
            </Title>
            <Text type="secondary">
              Manage users who can access the Bot Interaction Panel
            </Text>
          </div>
          <Space>
            <Button
              icon={<UploadOutlined />}
              onClick={() => setBulkUploadModalVisible(true)}
              size="large"
            >
              Bulk Upload
            </Button>
            <Button
              type="primary"
              icon={<UserAddOutlined />}
              onClick={() => setModalVisible(true)}
              size="large"
            >
              Add User
            </Button>
          </Space>
        </div>

        <Table
          columns={columns}
          dataSource={users}
          loading={loading}
          rowKey="id"
          pagination={{
            pageSize: 10,
            showTotal: (total) => `Total ${total} users`,
          }}
        />

        {/* Add User Modal */}
        <Modal
          title="Add New User"
          open={modalVisible}
          onCancel={() => {
            setModalVisible(false);
            form.resetFields();
          }}
          footer={null}
          width={500}
        >
          <Form
            form={form}
            layout="vertical"
            onFinish={handleCreateUser}
            requiredMark={false}
          >
            {isSuperAdmin && (
              <Form.Item
                name="organization_id"
                label="Organization / Company"
                rules={[{ required: true, message: 'Please select an organization' }]}
              >
                <Select placeholder="Select organization" showSearch optionFilterProp="children">
                  {organizations.map(org => (
                    <Select.Option key={org.id} value={org.id}>
                      {org.name}
                    </Select.Option>
                  ))}
                </Select>
              </Form.Item>
            )}

            <Form.Item
              name="full_name"
              label="Full Name"
              rules={[
                { required: true, message: 'Please enter full name' },
                { min: 2, message: 'Name must be at least 2 characters' },
              ]}
            >
              <Input placeholder="John Doe" />
            </Form.Item>

            <Form.Item
              name="email"
              label="Email ID"
              rules={[
                { required: true, message: 'Please enter email' },
                { type: 'email', message: 'Please enter a valid email' },
              ]}
            >
              <Input placeholder="john@company.com" />
            </Form.Item>

            <Form.Item
              name="mobile_number"
              label="Mobile Number"
              rules={[
                {
                  pattern: /^[+]?[(]?[0-9]{1,4}[)]?[-\s.]?[(]?[0-9]{1,4}[)]?[-\s.]?[0-9]{1,9}$/,
                  message: 'Please enter a valid mobile number',
                },
              ]}
            >
              <Input placeholder="+1234567890" />
            </Form.Item>

            <Form.Item
              name="password"
              label="Password"
              rules={[
                { required: true, message: 'Please enter password' },
                { min: 8, message: 'Password must be at least 8 characters' },
              ]}
            >
              <Input.Password placeholder="Create a strong password (min 8 characters)" />
            </Form.Item>

            <Form.Item style={{ marginBottom: 0, marginTop: 24 }}>
              <Space style={{ width: '100%', justifyContent: 'flex-end' }}>
                <Button onClick={() => {
                  setModalVisible(false);
                  form.resetFields();
                }}>
                  Cancel
                </Button>
                <Button type="primary" htmlType="submit" loading={loading}>
                  Add User
                </Button>
              </Space>
            </Form.Item>
          </Form>
        </Modal>

        {/* Bulk Upload Modal */}
        <Modal
          title="Bulk Upload Users"
          open={bulkUploadModalVisible}
          onCancel={() => {
            setBulkUploadModalVisible(false);
            setFileList([]);
          }}
          footer={null}
          width={600}
        >
          <div style={{ marginBottom: 16 }}>
            <Text>
              Upload a .xlsx or .csv file with the following columns:
            </Text>
            <ul>
              <li><Text strong>full_name</Text> (required)</li>
              <li><Text strong>email</Text> (required)</li>
              <li><Text strong>mobile_number</Text> (optional)</li>
              <li><Text strong>password</Text> (required, min 8 characters)</li>
            </ul>
          </div>

          <Upload.Dragger
            name="file"
            accept=".xlsx,.csv"
            multiple={false}
            fileList={fileList}
            beforeUpload={(file) => {
              // Validate file size (10MB max)
              const isLt10M = file.size / 1024 / 1024 < 10;
              if (!isLt10M) {
                message.error('File must be smaller than 10MB');
                return false;
              }

              setFileList([file as any]);
              return false; // Prevent auto upload
            }}
            onRemove={() => {
              setFileList([]);
            }}
          >
            <p className="ant-upload-drag-icon">
              <UploadOutlined style={{ fontSize: 48, color: '#1890ff' }} />
            </p>
            <p className="ant-upload-text">Click or drag file to this area to upload</p>
            <p className="ant-upload-hint">
              Support for .xlsx and .csv files (max 10MB). File should contain user details.
            </p>
          </Upload.Dragger>

          <div style={{ marginTop: 16, textAlign: 'right' }}>
            <Space>
              <Button onClick={() => {
                setBulkUploadModalVisible(false);
                setFileList([]);
              }}>
                Cancel
              </Button>
              <Button
                type="primary"
                loading={uploadLoading}
                disabled={fileList.length === 0}
                onClick={handleBulkUpload}
              >
                Upload Users
              </Button>
            </Space>
          </div>
        </Modal>
      </Card>
    </div>
  );
};

export default UserManagement;
