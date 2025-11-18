import React, { useState, useEffect } from 'react';
import { Card, Form, Input, Select, Switch, Button, Typography, Space, message, Divider, Spin } from 'antd';
import { RobotOutlined, SaveOutlined } from '@ant-design/icons';
import { botConfigService } from '../services/botConfigService';
import type { BotConfig as BotConfigType } from '../services/botConfigService';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

interface BotConfigForm {
  base_prompt: string;
  tone: string;
  context_retention: boolean;
  max_tokens: number;
  temperature: number;
  top_p: number;
  sensitive_topics_filtering: boolean;
  response_format: string;
}

const BotManagement: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [form] = Form.useForm();

  // Load current configuration
  useEffect(() => {
    const loadConfig = async () => {
      try {
        const config = await botConfigService.getConfig();
        form.setFieldsValue({
          base_prompt: config.base_prompt,
          tone: config.tone,
          context_retention: config.context_retention,
          max_tokens: config.max_tokens,
          temperature: config.temperature,
          top_p: config.top_p,
          sensitive_topics_filtering: config.sensitive_topics_filtering,
          response_format: config.response_format,
        });
      } catch (error) {
        message.error('Failed to load bot configuration');
        console.error('Load config error:', error);
      } finally {
        setInitialLoading(false);
      }
    };

    loadConfig();
  }, [form]);

  const handleSave = async (values: BotConfigForm) => {
    setLoading(true);
    try {
      await botConfigService.updateConfig({
        base_prompt: values.base_prompt,
        tone: values.tone,
        context_retention: values.context_retention,
        max_tokens: values.max_tokens,
        temperature: values.temperature,
        top_p: values.top_p,
        sensitive_topics_filtering: values.sensitive_topics_filtering,
        response_format: values.response_format,
      });
      message.success('Bot configuration saved successfully');
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to save configuration');
      console.error('Save config error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async () => {
    setLoading(true);
    try {
      const config = await botConfigService.resetConfig();
      form.setFieldsValue({
        base_prompt: config.base_prompt,
        tone: config.tone,
        context_retention: config.context_retention,
        max_tokens: config.max_tokens,
        temperature: config.temperature,
        top_p: config.top_p,
        sensitive_topics_filtering: config.sensitive_topics_filtering,
        response_format: config.response_format,
      });
      message.success('Configuration reset to defaults');
    } catch (error: any) {
      message.error(error.response?.data?.detail || 'Failed to reset configuration');
    } finally {
      setLoading(false);
    }
  };

  if (initialLoading) {
    return (
      <div style={{ padding: '24px', height: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div style={{ padding: '24px', height: '100%', overflowY: 'auto' }}>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <div>
          <Title level={2}>
            <RobotOutlined /> Bot Management
          </Title>
          <Paragraph type="secondary">
            Configure your bot's behavior, tone, and response settings. Changes will affect how the bot interacts with users.
          </Paragraph>
        </div>

        <Card>
          <Form
            form={form}
            layout="vertical"
            onFinish={handleSave}
          >
            {/* Base Prompt Section */}
            <Title level={4}>Base Prompt</Title>
            <Form.Item
              name="base_prompt"
              label="System Prompt"
              tooltip="This prompt defines the bot's persona and basic behavior"
              rules={[{ required: true, message: 'Base prompt is required' }]}
            >
              <TextArea
                rows={4}
                placeholder="Enter the base system prompt..."
              />
            </Form.Item>

            <Divider />

            {/* Personality & Tone */}
            <Title level={4}>Personality & Tone</Title>
            <Form.Item
              name="tone"
              label="Response Tone"
              tooltip="Define how the bot should communicate"
            >
              <Select>
                <Select.Option value="professional">Professional</Select.Option>
                <Select.Option value="friendly">Friendly</Select.Option>
                <Select.Option value="formal">Formal</Select.Option>
                <Select.Option value="casual">Casual</Select.Option>
                <Select.Option value="technical">Technical</Select.Option>
              </Select>
            </Form.Item>

            <Form.Item
              name="response_format"
              label="Response Format"
              tooltip="How detailed should the responses be"
            >
              <Select>
                <Select.Option value="concise">Concise</Select.Option>
                <Select.Option value="detailed">Detailed</Select.Option>
                <Select.Option value="step-by-step">Step by Step</Select.Option>
              </Select>
            </Form.Item>

            <Divider />

            {/* Advanced Settings */}
            <Title level={4}>Advanced Settings</Title>

            <Form.Item
              name="context_retention"
              label="Context Retention"
              valuePropName="checked"
              tooltip="Keep conversation history for better context understanding"
            >
              <Switch />
            </Form.Item>

            <Form.Item
              name="sensitive_topics_filtering"
              label="Sensitive Topics Filtering"
              valuePropName="checked"
              tooltip="Automatically filter and handle sensitive information"
            >
              <Switch />
            </Form.Item>

            <Form.Item
              name="max_tokens"
              label="Max Response Tokens"
              tooltip="Maximum length of bot responses (100-4000)"
            >
              <Input type="number" min={100} max={4000} />
            </Form.Item>

            <Form.Item
              name="temperature"
              label="Temperature"
              tooltip="Creativity level: 0 (focused) to 1 (creative)"
            >
              <Input type="number" min={0} max={1} step={0.1} />
            </Form.Item>

            <Form.Item
              name="top_p"
              label="Top P"
              tooltip="Nucleus sampling: controls response diversity (0-1)"
            >
              <Input type="number" min={0} max={1} step={0.1} />
            </Form.Item>

            <Divider />

            {/* Save Button */}
            <Form.Item>
              <Space>
                <Button
                  type="primary"
                  htmlType="submit"
                  icon={<SaveOutlined />}
                  loading={loading}
                  size="large"
                >
                  Save Configuration
                </Button>
                <Button
                  onClick={handleReset}
                  size="large"
                  loading={loading}
                >
                  Reset to Default
                </Button>
              </Space>
            </Form.Item>
          </Form>
        </Card>

        {/* Information Card */}
        <Card title="Information" type="inner">
          <Space direction="vertical">
            <Text>
              <strong>Base Prompt:</strong> Defines the bot's core behavior and personality. Make sure it aligns with your organization's communication style.
            </Text>
            <Text>
              <strong>Context Retention:</strong> When enabled, the bot remembers previous messages in a conversation for better context understanding.
            </Text>
            <Text>
              <strong>Sensitive Topics Filtering:</strong> Automatically detects and handles sensitive information like credentials, passwords, or confidential data.
            </Text>
            <Text>
              <strong>Temperature:</strong> Lower values (0.0-0.3) make responses more focused and deterministic. Higher values (0.7-1.0) make responses more creative.
            </Text>
          </Space>
        </Card>
      </Space>
    </div>
  );
};

export default BotManagement;
