import React, { useState } from 'react';
import {
  Card,
  Button,
  Space,
  Typography,
  message,
  Upload,
  Alert,
  List,
  Tag,
  Progress,
  Modal,
} from 'antd';
import type { UploadFile } from 'antd/es/upload/interface';
import {
  CloudUploadOutlined,
  CheckCircleOutlined,
  RobotOutlined,
  InboxOutlined,
  FilePdfOutlined,
  FileWordOutlined,
  FileTextOutlined,
  CloseCircleOutlined,
  LoadingOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { WorkflowTracker } from '../components/WorkflowTracker';
import type { WorkflowStep } from '../components/WorkflowTracker';
import api from '../services/api';

const { Title, Text, Paragraph } = Typography;
const { Dragger } = Upload;

interface ImportedSOP {
  fileName: string;
  inputSourceId?: number;
  sopId?: number;
  title?: string;
  status: 'pending' | 'uploaded' | 'generated' | 'validated' | 'published' | 'error';
  error?: string;
  qualityScore?: number;
}

const WorkflowImport: React.FC = () => {
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [importedSOPs, setImportedSOPs] = useState<ImportedSOP[]>([]);
  const [processedCount, setProcessedCount] = useState(0);

  const [steps, setSteps] = useState<WorkflowStep[]>([
    { title: 'Upload Documents', description: 'Upload existing SOPs', status: 'wait' },
    { title: 'Auto-validate', description: 'Quality check all SOPs', status: 'wait' },
    { title: 'RAG Ingestion', description: 'Publish to knowledge base', status: 'wait' },
    { title: 'Ready to Query', description: 'All SOPs available', status: 'wait' },
  ]);

  const updateStep = (stepIndex: number, updates: Partial<WorkflowStep>) => {
    setSteps((prev) =>
      prev.map((step, idx) => (idx === stepIndex ? { ...step, ...updates } : step))
    );
  };

  const uploadProps = {
    name: 'file',
    multiple: true,
    accept: '.pdf,.docx,.txt',
    fileList,
    beforeUpload: (file: File) => {
      const isPDF = file.type === 'application/pdf';
      const isWord = file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
      const isText = file.type === 'text/plain';

      if (!isPDF && !isWord && !isText) {
        message.error(`${file.name} is not a supported file type`);
        return Upload.LIST_IGNORE;
      }

      const isLt50M = file.size / 1024 / 1024 < 50;
      if (!isLt50M) {
        message.error(`${file.name} must be smaller than 50MB`);
        return Upload.LIST_IGNORE;
      }

      return false; // Prevent auto upload
    },
    onChange: (info) => {
      setFileList(info.fileList);
    },
    onRemove: (file) => {
      setFileList((prev) => prev.filter((item) => item.uid !== file.uid));
    },
  };

  const processFile = async (file: UploadFile): Promise<ImportedSOP> => {
    const importedSOP: ImportedSOP = {
      fileName: file.name,
      status: 'pending',
    };

    try {
      // Step 1: Upload file
      const formData = new FormData();
      formData.append('pdf_file', file.originFileObj as File);

      let uploadEndpoint = '';
      if (file.type === 'application/pdf') {
        uploadEndpoint = '/input/pdf';
      } else if (file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document') {
        uploadEndpoint = '/input/word';
      } else {
        uploadEndpoint = '/input/text';
      }

      const uploadResponse = await api.post(uploadEndpoint, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      importedSOP.inputSourceId = uploadResponse.data.id;
      importedSOP.status = 'uploaded';

      // Step 2: Generate SOP
      const generateResponse = await api.post(
        '/ai/generate',
        {
          input_source_id: uploadResponse.data.input_source_id,
          additional_context: 'Import existing SOP document',
        }
      );

      importedSOP.sopId = generateResponse.data.sop_id;
      importedSOP.title = generateResponse.data.title;
      importedSOP.status = 'generated';

      // Step 3: Validate
      const validateResponse = await api.post(
        '/ai/validate',
        { sop_id: generateResponse.data.sop_id }
      );

      importedSOP.qualityScore = Math.round(validateResponse.data.overall * 100);
      importedSOP.status = 'validated';

      // Step 4: Publish to RAG (if quality >= 90%)
      if (validateResponse.data.overall >= 0.9) {
        await api.post(`/rag/publish/${generateResponse.data.sop_id}`, {});
        importedSOP.status = 'published';
      } else {
        importedSOP.status = 'validated';
        importedSOP.error = 'Quality score below 90%. Manual review required.';
      }

      return importedSOP;
    } catch (error: any) {
      importedSOP.status = 'error';
      importedSOP.error = error.response?.data?.detail || 'Processing failed';
      return importedSOP;
    }
  };

  const handleStartImport = async () => {
    if (fileList.length === 0) {
      message.warning('Please upload at least one file');
      return;
    }

    updateStep(0, { status: 'finish', metadata: { files: fileList.length } });
    setCurrentStep(1);
    setLoading(true);
    setProcessedCount(0);

    const results: ImportedSOP[] = [];
    const total = fileList.length;

    updateStep(1, { status: 'process', progress: 0 });

    for (let i = 0; i < fileList.length; i++) {
      const file = fileList[i];
      const progress = Math.round(((i + 1) / total) * 100);
      updateStep(1, { progress });

      const result = await processFile(file);
      results.push(result);
      setProcessedCount(i + 1);
      setImportedSOPs([...results]); // Update UI progressively
    }

    setImportedSOPs(results);

    const successCount = results.filter((r) => r.status === 'published').length;
    const validatedCount = results.filter((r) => r.status === 'validated').length;
    const errorCount = results.filter((r) => r.status === 'error').length;

    updateStep(1, {
      status: 'finish',
      metadata: { published: successCount, validated: validatedCount, errors: errorCount },
    });

    if (successCount > 0) {
      updateStep(2, { status: 'finish', metadata: { published: successCount } });
      updateStep(3, { status: 'finish' });
      message.success(`Successfully imported ${successCount} SOPs!`);
      setCurrentStep(3);
    } else if (validatedCount > 0) {
      message.warning(`${validatedCount} SOPs validated but need manual review`);
      setCurrentStep(2);
      updateStep(2, { status: 'finish', metadata: { validated: validatedCount } });
    } else {
      updateStep(1, { status: 'error', error: 'All imports failed' });
      message.error('Failed to import SOPs');
    }

    setLoading(false);
  };

  const getStatusIcon = (status: ImportedSOP['status']) => {
    switch (status) {
      case 'published':
        return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'validated':
        return <CheckCircleOutlined style={{ color: '#faad14' }} />;
      case 'error':
        return <CloseCircleOutlined style={{ color: '#ff4d4f' }} />;
      default:
        return <LoadingOutlined />;
    }
  };

  const getStatusTag = (status: ImportedSOP['status']) => {
    const tagMap = {
      pending: <Tag>Pending</Tag>,
      uploaded: <Tag color="blue">Uploaded</Tag>,
      generated: <Tag color="cyan">Generated</Tag>,
      validated: <Tag color="orange">Validated</Tag>,
      published: <Tag color="green">Published</Tag>,
      error: <Tag color="red">Error</Tag>,
    };
    return tagMap[status];
  };

  return (
    <div style={{ padding: '24px',  }}>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Header */}
        <div>
          <Button onClick={() => navigate('/dashboard')}>← Back to Dashboard</Button>
          <Title level={2} style={{ marginTop: 16 }}>
            <CloudUploadOutlined /> Workflow 3: Import Existing SOPs
          </Title>
          <Paragraph>Quick ingestion: Upload existing SOPs and publish them to the knowledge base</Paragraph>
        </div>

        {/* Workflow Tracker */}
        <WorkflowTracker steps={steps} currentStep={currentStep} title="Import Workflow Progress" />

        {/* Step 1: Upload Documents */}
        {currentStep === 0 && (
          <Card
            title="Step 1: Upload Documents"
            extra={
              <Button
                type="primary"
                onClick={handleStartImport}
                disabled={fileList.length === 0}
                icon={<CloudUploadOutlined />}
              >
                Start Import ({fileList.length} files)
              </Button>
            }
          >
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              <Alert
                message="Upload Existing SOPs"
                description="Upload your existing SOP documents in PDF, Word (.docx), or Text format. Each document will be automatically processed, validated, and published to the knowledge base."
                type="info"
                showIcon
              />

              <Dragger {...uploadProps}>
                <p className="ant-upload-drag-icon">
                  <InboxOutlined />
                </p>
                <p className="ant-upload-text">Click or drag files to upload</p>
                <p className="ant-upload-hint">
                  Support for bulk upload. Accepts PDF, Word (.docx), and Text files (Max 50MB each)
                </p>
              </Dragger>

              {fileList.length > 0 && (
                <div>
                  <Text strong>Ready to import:</Text>
                  <List
                    size="small"
                    bordered
                    dataSource={fileList}
                    renderItem={(file) => (
                      <List.Item>
                        <Space>
                          {file.type === 'application/pdf' && <FilePdfOutlined />}
                          {file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' && (
                            <FileWordOutlined />
                          )}
                          {file.type === 'text/plain' && <FileTextOutlined />}
                          <Text>{file.name}</Text>
                          <Text type="secondary">({(file.size! / 1024 / 1024).toFixed(2)} MB)</Text>
                        </Space>
                      </List.Item>
                    )}
                  />
                </div>
              )}
            </Space>
          </Card>
        )}

        {/* Step 2 & 3: Processing */}
        {(currentStep === 1 || currentStep === 2) && (
          <Card title="Processing Documents">
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              {loading && (
                <div>
                  <Text>Processing: {processedCount} / {fileList.length}</Text>
                  <Progress
                    percent={Math.round((processedCount / fileList.length) * 100)}
                    status="active"
                  />
                </div>
              )}

              {importedSOPs.length > 0 && (
                <List
                  header={<Text strong>Import Results</Text>}
                  bordered
                  dataSource={importedSOPs}
                  renderItem={(item) => (
                    <List.Item>
                      <List.Item.Meta
                        avatar={getStatusIcon(item.status)}
                        title={
                          <Space>
                            <Text>{item.fileName}</Text>
                            {getStatusTag(item.status)}
                            {item.qualityScore && <Tag color="blue">{item.qualityScore}%</Tag>}
                          </Space>
                        }
                        description={
                          <Space direction="vertical" size={0}>
                            {item.title && <Text type="secondary">SOP Title: {item.title}</Text>}
                            {item.error && <Text type="danger">{item.error}</Text>}
                            {item.sopId && (
                              <Button type="link" size="small" onClick={() => navigate(`/sops/${item.sopId}`)}>
                                View SOP
                              </Button>
                            )}
                          </Space>
                        }
                      />
                    </List.Item>
                  )}
                />
              )}
            </Space>
          </Card>
        )}

        {/* Step 4: Complete */}
        {currentStep === 3 && (
          <Card title="🎉 Import Workflow Complete!">
            <Space direction="vertical" size="large" style={{ width: '100%' }}>
              <Alert
                message="SOPs Successfully Imported"
                description="All SOPs have been processed and published to the knowledge base!"
                type="success"
                showIcon
                icon={<CheckCircleOutlined />}
              />

              <div>
                <Text strong>Import Summary:</Text>
                <ul>
                  <li>Total Files: {fileList.length}</li>
                  <li>Successfully Published: {importedSOPs.filter((s) => s.status === 'published').length}</li>
                  <li>Validated (Manual Review): {importedSOPs.filter((s) => s.status === 'validated').length}</li>
                  <li>Failed: {importedSOPs.filter((s) => s.status === 'error').length}</li>
                </ul>
              </div>

              <List
                header={<Text strong>Imported SOPs</Text>}
                bordered
                dataSource={importedSOPs.filter((s) => s.sopId)}
                renderItem={(item) => (
                  <List.Item
                    actions={[
                      <Button key="view" type="link" onClick={() => navigate(`/sops/${item.sopId}`)}>
                        View
                      </Button>,
                    ]}
                  >
                    <List.Item.Meta
                      title={item.title || item.fileName}
                      description={
                        <Space>
                          {getStatusTag(item.status)}
                          {item.qualityScore && <Tag color="blue">Quality: {item.qualityScore}%</Tag>}
                        </Space>
                      }
                    />
                  </List.Item>
                )}
              />

              <Space>
                <Button type="primary" icon={<RobotOutlined />} onClick={() => navigate('/knowledge-bot')}>
                  Try Knowledge Bot
                </Button>
                <Button onClick={() => navigate('/sops')}>View All SOPs</Button>
                <Button onClick={() => navigate('/dashboard')}>Back to Dashboard</Button>
              </Space>
            </Space>
          </Card>
        )}
      </Space>
    </div>
  );
};

export default WorkflowImport;
