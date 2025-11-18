import React, { useState } from 'react';
import { Upload, Card, Space, Typography, message, Progress } from 'antd';
import { InboxOutlined, FileTextOutlined, FilePdfOutlined } from '@ant-design/icons';
import type { UploadProps } from 'antd';

const { Dragger } = Upload;
const { Text, Title } = Typography;

interface FileUploadProps {
  fileType: 'pdf' | 'word';
  onUploadComplete: (data: {
    text: string;
    inputSourceId: number;
    metadata?: any;
  }) => void;
  onCancel?: () => void;
}

const FileUpload: React.FC<FileUploadProps> = ({
  fileType,
  onUploadComplete,
  onCancel,
}) => {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);

  const uploadProps: UploadProps = {
    name: fileType === 'pdf' ? 'pdf_file' : 'word_file',
    multiple: false,
    accept: fileType === 'pdf' ? '.pdf' : '.docx,.doc',
    beforeUpload: async (file) => {
      // Validate file size (50 MB limit)
      const maxSize = 50 * 1024 * 1024; // 50 MB
      if (file.size > maxSize) {
        message.error(
          `File too large: ${(file.size / 1024 / 1024).toFixed(2)} MB. Maximum allowed: 50 MB`
        );
        return Upload.LIST_IGNORE;
      }

      // Validate file type
      if (fileType === 'pdf' && file.type !== 'application/pdf') {
        message.error('Please upload a PDF file');
        return Upload.LIST_IGNORE;
      }

      if (
        fileType === 'word' &&
        !file.type.includes('msword') &&
        !file.type.includes('wordprocessingml')
      ) {
        message.error('Please upload a Word document (.docx)');
        return Upload.LIST_IGNORE;
      }

      // Upload file
      await handleUpload(file);

      return false; // Prevent default upload behavior
    },
    showUploadList: false,
  };

  const handleUpload = async (file: File) => {
    setUploading(true);
    setProgress(0);

    try {
      const formData = new FormData();
      formData.append(fileType === 'pdf' ? 'pdf_file' : 'word_file', file);

      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      // Simulate progress
      const progressInterval = setInterval(() => {
        setProgress((prev) => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

      const endpoint =
        fileType === 'pdf'
          ? 'http://localhost:8000/api/v1/input/pdf'
          : 'http://localhost:8000/api/v1/input/word';

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${authData?.state?.token}`,
        },
        body: formData,
      });

      clearInterval(progressInterval);
      setProgress(100);

      if (!response.ok) {
        throw new Error('Upload failed');
      }

      const data = await response.json();

      message.success(`${fileType.toUpperCase()} processed successfully!`);

      setTimeout(() => {
        onUploadComplete({
          text: data.text,
          inputSourceId: data.input_source_id,
          metadata: data.metadata,
        });
      }, 500);
    } catch (error: any) {
      message.error(error.message || `Failed to process ${fileType.toUpperCase()}`);
      setProgress(0);
    } finally {
      setUploading(false);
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
          <Title level={4}>
            {fileType === 'pdf' ? 'PDF' : 'Word Document'} Upload
          </Title>
          <Text type="secondary">
            Upload a {fileType === 'pdf' ? 'PDF file' : 'Word document'} to extract content for
            your SOP
          </Text>
        </div>

        <Dragger {...uploadProps} disabled={uploading}>
          <p className="ant-upload-drag-icon">
            {fileType === 'pdf' ? (
              <FilePdfOutlined style={{ fontSize: 48, color: '#ff4d4f' }} />
            ) : (
              <FileTextOutlined style={{ fontSize: 48, color: '#1890ff' }} />
            )}
          </p>
          <p className="ant-upload-text">
            Click or drag {fileType === 'pdf' ? 'PDF' : 'Word'} file to this area
          </p>
          <p className="ant-upload-hint">
            {fileType === 'pdf'
              ? 'Support for PDF files up to 50 MB'
              : 'Support for .docx files up to 50 MB'}
          </p>
        </Dragger>

        {uploading && (
          <div>
            <Progress percent={progress} status="active" />
            <Text type="secondary" style={{ display: 'block', textAlign: 'center', marginTop: 8 }}>
              {progress < 90
                ? `Uploading ${fileType.toUpperCase()}...`
                : `Extracting text from ${fileType.toUpperCase()}...`}
            </Text>
          </div>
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
              {fileType === 'pdf' ? (
                <>
                  <li>Text-based PDFs work best</li>
                  <li>Scanned images may not extract properly</li>
                  <li>Tables and formatting will be preserved</li>
                </>
              ) : (
                <>
                  <li>Use .docx format (not .doc)</li>
                  <li>All paragraphs and tables will be extracted</li>
                  <li>Formatting will be simplified</li>
                </>
              )}
              <li>Maximum file size: 50 MB</li>
            </ul>
          </Text>
        </div>
      </Space>
    </Card>
  );
};

export default FileUpload;
