import React, { useState } from 'react';
import { Input, Button, Card, Space, Typography, message, Spin, Alert } from 'antd';
import { LinkOutlined, GlobalOutlined } from '@ant-design/icons';

const { Text, Title } = Typography;

interface URLInputProps {
  onScrapingComplete: (data: {
    text: string;
    inputSourceId: number;
    metadata?: any;
  }) => void;
  onCancel?: () => void;
}

const URLInput: React.FC<URLInputProps> = ({ onScrapingComplete, onCancel }) => {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [metadata, setMetadata] = useState<any>(null);

  const handleScrape = async () => {
    if (!url) {
      message.warning('Please enter a URL');
      return;
    }

    // Basic URL validation
    try {
      new URL(url);
    } catch {
      message.error('Please enter a valid URL (e.g., https://example.com)');
      return;
    }

    setLoading(true);
    setMetadata(null);

    try {
      const formData = new FormData();
      formData.append('url', url);

      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      const response = await fetch('http://localhost:8000/api/v1/input/url', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${authData?.state?.token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Failed to scrape URL');
      }

      const data = await response.json();

      setMetadata(data.metadata);

      message.success('URL scraped successfully!');

      setTimeout(() => {
        onScrapingComplete({
          text: data.text,
          inputSourceId: data.input_source_id,
          metadata: data.metadata,
        });
      }, 1000);
    } catch (error: any) {
      message.error(error.message || 'Failed to scrape URL');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card
      style={{
        maxWidth: 600,
        margin: '0 auto',
      }}
    >
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <div style={{ textAlign: 'center' }}>
          <Title level={4}>URL Scraping</Title>
          <Text type="secondary">
            Enter a URL to scrape content from a web page
          </Text>
        </div>

        <Space.Compact style={{ width: '100%' }} size="large">
          <Input
            prefix={<LinkOutlined />}
            placeholder="https://example.com/article"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            onPressEnter={handleScrape}
            disabled={loading}
            size="large"
          />
          <Button
            type="primary"
            icon={<GlobalOutlined />}
            onClick={handleScrape}
            loading={loading}
            size="large"
          >
            Scrape
          </Button>
        </Space.Compact>

        {loading && (
          <div style={{ textAlign: 'center', padding: '20px 0' }}>
            <Space direction="vertical">
              <Spin size="large" />
              <Text>Scraping webpage...</Text>
            </Space>
          </div>
        )}

        {metadata && !loading && (
          <Alert
            message="Content Preview"
            description={
              <Space direction="vertical" size="small">
                {metadata.title && (
                  <div>
                    <Text strong>Title:</Text> <Text>{metadata.title}</Text>
                  </div>
                )}
                {metadata.description && (
                  <div>
                    <Text strong>Description:</Text> <Text>{metadata.description}</Text>
                  </div>
                )}
                {metadata.author && (
                  <div>
                    <Text strong>Author:</Text> <Text>{metadata.author}</Text>
                  </div>
                )}
                {metadata.word_count && (
                  <div>
                    <Text strong>Word Count:</Text>{' '}
                    <Text>{metadata.word_count.toLocaleString()}</Text>
                  </div>
                )}
              </Space>
            }
            type="success"
            showIcon
          />
        )}

        {/* Tips */}
        <div
          style={{
            background: '#f0f2f5',
            padding: '12px',
            borderRadius: '8px',
          }}
        >
          <Text type="secondary" style={{ fontSize: '12px' }}>
            <strong>Tips:</strong>
            <ul style={{ margin: '8px 0 0 20px', padding: 0 }}>
              <li>Works best with article-style pages</li>
              <li>Main content is automatically extracted</li>
              <li>Navigation, ads, and sidebars are filtered out</li>
              <li>Supports most public websites</li>
              <li>Some sites may block automated scraping</li>
            </ul>
          </Text>
        </div>

        {/* Example URLs */}
        <div>
          <Text type="secondary" strong>
            Try these examples:
          </Text>
          <ul style={{ margin: '8px 0 0 20px', padding: 0 }}>
            <li>
              <Text
                copyable
                type="secondary"
                style={{ fontSize: '12px', cursor: 'pointer' }}
                onClick={() =>
                  setUrl('https://en.wikipedia.org/wiki/Standard_operating_procedure')
                }
              >
                https://en.wikipedia.org/wiki/Standard_operating_procedure
              </Text>
            </li>
            <li>
              <Text
                copyable
                type="secondary"
                style={{ fontSize: '12px', cursor: 'pointer' }}
                onClick={() =>
                  setUrl('https://www.process.st/checklist/what-is-a-sop/')
                }
              >
                https://www.process.st/checklist/what-is-a-sop/
              </Text>
            </li>
          </ul>
        </div>
      </Space>
    </Card>
  );
};

export default URLInput;
