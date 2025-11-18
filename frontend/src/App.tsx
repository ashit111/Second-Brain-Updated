import { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom';
import { Layout, Menu, Button, Space, Typography, Avatar, Tag, Alert, Modal } from 'antd';
import {
  RobotOutlined,
  LogoutOutlined,
  UserOutlined,
  HomeOutlined,
  EditOutlined,
  CloudUploadOutlined,
  TeamOutlined,
  ThunderboltOutlined,
  PlusCircleOutlined,
  DashboardOutlined,
  SwapOutlined,
  CloseCircleOutlined,
  BulbOutlined,
  DeploymentUnitOutlined,
  LockOutlined,
} from '@ant-design/icons';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useAuthStore } from './store/authStore';
import Login from './pages/Login';
import Register from './pages/Register';
import { BotInteractionPanel } from './components/BotInteractionPanel';
import Brain from './pages/Brain';
import BotManagement from './pages/BotManagement';
import InstanceManagement from './pages/InstanceManagement';
import SOPList from './pages/SOPList';
import CreateSOP from './pages/CreateSOP';
import SOPDetail from './pages/SOPDetail';
import EditSOP from './pages/EditSOP';
import UserManagement from './pages/UserManagement';
import { organizationService, type Organization, type FeatureAvailability } from './services/organizationService';
import './App.css';

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

function AppContent() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, user, logout, selectedInstanceId, setSelectedInstance } = useAuthStore();
  const [collapsed, setCollapsed] = useState(false);
  const [selectedInstanceName, setSelectedInstanceName] = useState<string | null>(null);
  const [featureAvailability, setFeatureAvailability] = useState<FeatureAvailability | null>(null);

  // Redirect to login if not authenticated
  useEffect(() => {
    if (!isAuthenticated && location.pathname !== '/register') {
      navigate('/login');
    }
  }, [isAuthenticated, location.pathname, navigate]);

  // Fetch selected instance name when instance ID changes
  useEffect(() => {
    const fetchInstanceName = async () => {
      if (selectedInstanceId) {
        try {
          const instance = await organizationService.getOrganization(selectedInstanceId);
          setSelectedInstanceName(instance.name);
        } catch (error) {
          console.error('Failed to fetch instance name:', error);
          setSelectedInstanceName('Unknown Instance');
        }
      } else {
        setSelectedInstanceName(null);
      }
    };

    if (user?.role === 'super_admin') {
      fetchInstanceName();
    }
  }, [selectedInstanceId, user?.role]);

  // Load feature availability for current organization
  useEffect(() => {
    const loadFeatureAvailability = async () => {
      if (!user) {
        console.log('[App] No user, skipping feature availability load');
        return;
      }

      try {
        const orgId = selectedInstanceId || user.organization_id;
        console.log('[App] Loading feature availability for orgId:', orgId, 'selectedInstanceId:', selectedInstanceId, 'user.organization_id:', user.organization_id);
        const features = await organizationService.getFeatureAvailability(orgId);
        console.log('[App] Loaded features:', features);
        setFeatureAvailability(features);
      } catch (error) {
        console.error('[App] Failed to load feature availability:', error);
      }
    };

    loadFeatureAvailability();
  }, [user, selectedInstanceId]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  // Get selected menu key and open keys based on current path
  const getSelectedKey = () => {
    const path = location.pathname;
    if (path === '/brain' || path === '/dashboard' || path === '/') return 'brain-dashboard';
    if (path.startsWith('/brain/create')) return 'brain-create';
    if (path.startsWith('/brain/update')) return 'brain-update';
    if (path.startsWith('/brain/import')) return 'brain-import';
    if (path.startsWith('/users')) return 'users';
    if (path.startsWith('/bot-management')) return 'bot-management';
    if (path.startsWith('/instance-management')) return 'instance-management';
    if (path.startsWith('/bot-interaction')) return 'bot-interaction';
    if (path.startsWith('/sops/create')) return 'create';
    if (path.startsWith('/sops')) return 'sops';
    return 'brain-dashboard';
  };

  const getOpenKeys = () => {
    const path = location.pathname;
    if (path.startsWith('/brain')) return ['brain'];
    return [];
  };

  // Role-based menu items
  const userRole = user?.role || 'user';
  const isAdmin = userRole === 'admin' || userRole === 'super_admin';
  const isSuperAdmin = userRole === 'super_admin';

  // Handler for Update Existing workflow - show modal if locked
  const handleUpdateClick = () => {
    if (featureAvailability && !featureAvailability.can_update) {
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
    navigate('/brain/update');
  };

  // Build menu based on role
  const menuItems = [];

  // Regular user: Only Bot Interaction Panel
  if (userRole === 'user') {
    menuItems.push({
      key: 'bot-interaction',
      icon: <RobotOutlined />,
      label: 'Bot Interaction Panel',
      onClick: () => navigate('/bot-interaction'),
    });
  }

  // Admin: Full access except Instance Management
  if (isAdmin) {
    // Build Brain submenu children dynamically based on feature availability
    const brainChildren = [
      {
        key: 'brain-dashboard',
        icon: <DashboardOutlined />,
        label: 'Dashboard',
        onClick: () => navigate('/brain'),
      },
      {
        key: 'brain-create',
        icon: <PlusCircleOutlined />,
        label: 'Create from Scratch',
        onClick: () => navigate('/brain/create'),
      },
    ];

    // Conditionally add Update Existing with lock icon if feature is locked
    const isUpdateLocked = featureAvailability !== null && !featureAvailability.can_update;
    brainChildren.push({
      key: 'brain-update',
      icon: isUpdateLocked ? <LockOutlined /> : <EditOutlined />,
      label: isUpdateLocked ? (
        <span>
          Update Existing <Tag color="orange" style={{ marginLeft: 4, fontSize: 10 }}>Locked</Tag>
        </span>
      ) : 'Update Existing',
      onClick: handleUpdateClick,
    } as any);

    brainChildren.push({
      key: 'brain-import',
      icon: <CloudUploadOutlined />,
      label: 'Import SOPs',
      onClick: () => navigate('/brain/import'),
    });

    menuItems.push(
      {
        key: 'brain',
        icon: <ThunderboltOutlined />,
        label: 'The Brain',
        children: brainChildren,
      },
      {
        type: 'divider' as const,
      },
      {
        key: 'bot-management',
        icon: <EditOutlined />,
        label: 'Bot Management',
        onClick: () => navigate('/bot-management'),
      },
      {
        key: 'users',
        icon: <TeamOutlined />,
        label: 'User Management',
        onClick: () => navigate('/users'),
      },
      {
        key: 'bot-interaction',
        icon: <RobotOutlined />,
        label: 'Bot Interaction Panel',
        onClick: () => navigate('/bot-interaction'),
      }
    );
  }

  // Super Admin only: Instance Management
  if (isSuperAdmin) {
    menuItems.splice(2, 0, {
      key: 'instance-management',
      icon: <CloudUploadOutlined />,
      label: 'Instance & Admin Management',
      onClick: () => navigate('/instance-management'),
    });
  }

  // Show login/register pages without layout
  if (!isAuthenticated) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        style={{
          overflow: 'auto',
          height: '100vh',
          position: 'fixed',
          left: 0,
          top: 0,
          bottom: 0,
        }}
      >
        <div
          style={{
            height: 32,
            margin: 16,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white',
            fontSize: 18,
            fontWeight: 'bold',
            gap: 8,
          }}
        >
          <DeploymentUnitOutlined style={{ fontSize: 24 }} />
          {!collapsed && 'Second Brain'}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[getSelectedKey()]}
          defaultOpenKeys={getOpenKeys()}
          items={menuItems}
        />
      </Sider>
      <Layout style={{ marginLeft: collapsed ? 80 : 200, transition: 'all 0.2s' }}>
        <Header
          style={{
            padding: '0 24px',
            background: '#fff',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            boxShadow: '0 1px 4px rgba(0,21,41,.08)',
          }}
        >
          <Text strong style={{ fontSize: 20 }}>
            Knowledge Base Management
          </Text>
          <Space align="center" size="middle">
            <Avatar icon={<UserOutlined />} />
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Text>{user?.full_name || user?.email}</Text>
              <Tag color={userRole === 'super_admin' ? 'red' : userRole === 'admin' ? 'blue' : 'green'} style={{ margin: 0 }}>
                {userRole.replace('_', ' ').toUpperCase()}
              </Tag>
            </div>
            <Button
              type="text"
              icon={<LogoutOutlined />}
              onClick={handleLogout}
            >
              Logout
            </Button>
          </Space>
        </Header>

        {/* Instance Context Banner for Super Admin */}
        {isSuperAdmin && selectedInstanceId && selectedInstanceName && (
          <Alert
            message={
              <Space>
                <SwapOutlined />
                <Text strong>Viewing Instance:</Text>
                <Text style={{ fontSize: 14 }}>{selectedInstanceName}</Text>
                <Text type="secondary" style={{ fontSize: 12 }}>
                  (ID: {selectedInstanceId})
                </Text>
              </Space>
            }
            description="All data displayed and actions performed are scoped to this instance only."
            type="info"
            showIcon
            closable
            onClose={() => setSelectedInstance(null)}
            closeIcon={
              <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                <CloseCircleOutlined />
                <span style={{ fontSize: '12px' }}>Clear Filter</span>
              </span>
            }
            style={{
              margin: '0',
              borderRadius: 0,
              borderLeft: 0,
              borderRight: 0,
            }}
          />
        )}

        <Content style={{
          margin: isSuperAdmin && selectedInstanceId ? '0 16px' : '24px 16px 0',
          height: isSuperAdmin && selectedInstanceId ? 'calc(100vh - 64px - 72px)' : 'calc(100vh - 64px)',
          overflow: 'auto'
        }}>
          <Routes>
            {/* Default route based on role */}
            <Route path="/" element={<Navigate to={isAdmin ? "/brain" : "/bot-interaction"} replace />} />

            {/* Admin and Super Admin routes */}
            {isAdmin && (
              <>
                <Route path="/brain" element={<Brain />} />
                <Route path="/brain/create" element={<Brain />} />
                <Route path="/brain/update" element={<Brain />} />
                <Route path="/brain/import" element={<Brain />} />
                <Route path="/bot-management" element={<BotManagement />} />
                <Route path="/users" element={<UserManagement />} />
                <Route path="/sops" element={<SOPList />} />
                <Route path="/sops/create" element={<CreateSOP />} />
                <Route path="/sops/:id" element={<SOPDetail />} />
                <Route path="/sops/:id/edit" element={<EditSOP />} />
              </>
            )}

            {/* Super Admin only routes */}
            {isSuperAdmin && (
              <Route path="/instance-management" element={<InstanceManagement />} />
            )}

            {/* All users can access Bot Interaction Panel */}
            <Route path="/bot-interaction" element={<BotInteractionPanel />} />

            {/* Redirect unauthorized access */}
            <Route path="*" element={<Navigate to={isAdmin ? "/brain" : "/bot-interaction"} replace />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppContent />
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
