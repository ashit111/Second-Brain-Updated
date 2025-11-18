import React, { useEffect, useState } from 'react';
import {
  Card,
  Button,
  Space,
  Typography,
  message,
  Spin,
  Input,
  Form,
  Select,
} from 'antd';
import {
  ArrowLeftOutlined,
  SaveOutlined,
} from '@ant-design/icons';
import { useNavigate, useParams } from 'react-router-dom';
import { sopService, type SOP } from '../services/sopService';

const { Title } = Typography;
const { TextArea } = Input;

const EditSOP: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [sop, setSop] = useState<SOP | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [form] = Form.useForm();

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
      form.setFieldsValue({
        title: data.title,
        description: data.description || '',
        content: data.content,
        status: data.status,
      });
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to load SOP');
      navigate('/sops');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      const values = await form.validateFields();

      if (!sop) return;

      setSaving(true);

      await sopService.updateSOP(sop.id, {
        title: values.title,
        description: values.description,
        content: values.content,
        status: values.status,
      });

      message.success('SOP updated successfully!');
      navigate(`/sops/${sop.id}`);
    } catch (error: any) {
      if (error.errorFields) {
        message.error('Please fill in all required fields');
      } else {
        message.error(error.response?.data?.detail || 'Failed to update SOP');
      }
    } finally {
      setSaving(false);
    }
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
          onClick={() => navigate(`/sops/${sop.id}`)}
        >
          Back
        </Button>
        <Title level={3} style={{ margin: 0 }}>
          Edit SOP
        </Title>
      </div>

      <Card>
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSave}
        >
          <Form.Item
            label="Title"
            name="title"
            rules={[
              { required: true, message: 'Please enter a title' },
              { min: 5, message: 'Title must be at least 5 characters' },
              { max: 500, message: 'Title cannot exceed 500 characters' },
            ]}
          >
            <Input placeholder="Enter SOP title" size="large" />
          </Form.Item>

          <Form.Item
            label="Description"
            name="description"
          >
            <TextArea
              placeholder="Enter a brief description (optional)"
              rows={3}
              showCount
              maxLength={1000}
            />
          </Form.Item>

          <Form.Item
            label="Status"
            name="status"
            rules={[{ required: true, message: 'Please select a status' }]}
          >
            <Select size="large">
              <Select.Option value="draft">Draft</Select.Option>
              <Select.Option value="published">Published</Select.Option>
              <Select.Option value="archived">Archived</Select.Option>
            </Select>
          </Form.Item>

          <Form.Item
            label="Content"
            name="content"
            rules={[
              { required: true, message: 'Please enter content' },
              { min: 10, message: 'Content must be at least 10 characters' },
            ]}
            extra="Edit the SOP content in markdown format"
          >
            <TextArea
              placeholder="Enter SOP content"
              rows={20}
              showCount
              style={{ fontFamily: 'monospace', fontSize: '14px' }}
            />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button
                type="primary"
                htmlType="submit"
                icon={<SaveOutlined />}
                loading={saving}
                size="large"
              >
                Save Changes
              </Button>
              <Button
                onClick={() => navigate(`/sops/${sop.id}`)}
                size="large"
              >
                Cancel
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default EditSOP;
