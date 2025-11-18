import { useState } from 'react';
import { Form, Input, Button, Card, message, Typography } from 'antd';
import { LockOutlined, DeploymentUnitOutlined } from '@ant-design/icons';
import './Login.css';

const { Title, Text } = Typography;

interface LoginProps {
  onLogin: (token: string) => void;
}

export const Login: React.FC<LoginProps> = ({ onLogin }) => {
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (values: { token: string }) => {
    setLoading(true);
    try {
      // Validate token by making a test request
      const response = await fetch(`${import.meta.env.VITE_API_URL}/api/v1/health`, {
        headers: {
          'Authorization': `Bearer ${values.token}`,
        },
      });

      if (response.ok) {
        message.success('Login successful!');
        onLogin(values.token);
      } else if (response.status === 401) {
        message.error('Invalid access token. Please try again.');
      } else {
        message.error('Login failed. Please try again.');
      }
    } catch (error) {
      console.error('Login error:', error);
      message.error('Unable to connect to server. Please check your connection.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      <Card className="login-card">
        <div className="login-header">
          <div className="spinach-logo" style={{
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            borderRadius: '50%',
            width: '80px',
            height: '80px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            margin: '0 auto 20px',
            boxShadow: '0 8px 20px rgba(102, 126, 234, 0.4)'
          }}>
            <DeploymentUnitOutlined style={{ fontSize: 40, color: 'white' }} />
          </div>
          <Title level={2} className="login-title">
            Second Brain Knowledge Bot
          </Title>
          <Text type="secondary" className="login-subtitle">
            Intelligent Knowledge Management Platform
          </Text>
        </div>

        <Form
          name="login"
          onFinish={handleSubmit}
          layout="vertical"
          size="large"
          className="login-form"
        >
          <Form.Item
            name="token"
            label="Access Token"
            rules={[
              { required: true, message: 'Please enter your access token' },
              { min: 10, message: 'Token must be at least 10 characters' },
            ]}
          >
            <Input.Password
              prefix={<LockOutlined />}
              placeholder="Enter your access token"
              autoComplete="off"
            />
          </Form.Item>

          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              loading={loading}
              block
              className="login-button"
            >
              Login
            </Button>
          </Form.Item>
        </Form>

        <div className="login-footer">
          <Text type="secondary" className="login-help">
            Don't have an access token? Contact your team administrator.
          </Text>
        </div>
      </Card>
    </div>
  );
};
