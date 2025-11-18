import React, { useState } from 'react';
import {
  Layout,
  Card,
  Tabs,
  Steps,
  Button,
  Space,
  Typography,
  message,
  Input,
  Spin,
  Alert,
  Divider,
  Tag,
  Progress,
  Modal,
} from 'antd';
import {
  AudioOutlined,
  FilePdfOutlined,
  FileWordOutlined,
  LinkOutlined,
  EditOutlined,
  CheckCircleOutlined,
  RocketOutlined,
  ReloadOutlined,
  ArrowLeftOutlined,
  SaveOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import VoiceRecorder from '../components/VoiceRecorder';
import FileUpload from '../components/FileUpload';
import URLInput from '../components/URLInput';
import { useAuthStore } from '../store/authStore';

const { Header, Content } = Layout;
const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

interface InputData {
  text: string;
  inputSourceId: number;
  metadata?: any;
}

interface GeneratedSOP {
  sop_id: number;
  title: string;
  content: string;
  metadata: any;
  word_count: number;
  estimated_chunks: number;
  tokens_used?: number;
}

interface QualityScores {
  overall: number;
  passed: boolean;
  threshold: number;
  completeness: {
    score: number;
    weight: number;
    feedback: string;
  };
  clarity: {
    score: number;
    weight: number;
    feedback: string;
  };
  actionability: {
    score: number;
    weight: number;
    feedback: string;
  };
  structure: {
    score: number;
    weight: number;
    feedback: string;
  };
  grammar: {
    score: number;
    weight: number;
    feedback: string;
  };
  suggestions: string[];
}

const CreateSOP: React.FC = () => {
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);

  // Step management
  const [currentStep, setCurrentStep] = useState(0);

  // Input data
  const [activeTab, setActiveTab] = useState('voice');
  const [inputData, setInputData] = useState<InputData | null>(null);
  const [manualText, setManualText] = useState('');

  // AI Generation
  const [generating, setGenerating] = useState(false);
  const [generatedSOP, setGeneratedSOP] = useState<GeneratedSOP | null>(null);

  // Quality Validation
  const [validating, setValidating] = useState(false);
  const [qualityScores, setQualityScores] = useState<QualityScores | null>(null);

  // Regeneration
  const [regenerating, setRegenerating] = useState(false);
  const [additionalInstructions, setAdditionalInstructions] = useState('');
  const [showRegenerateModal, setShowRegenerateModal] = useState(false);

  const steps = [
    {
      title: 'Input',
      icon: <EditOutlined />,
      description: 'Choose input method',
    },
    {
      title: 'Generate',
      icon: <RocketOutlined />,
      description: 'AI generates SOP',
    },
    {
      title: 'Validate',
      icon: <CheckCircleOutlined />,
      description: 'Quality check',
    },
  ];

  // Handle input completion from any method
  const handleInputComplete = (data: InputData) => {
    setInputData(data);
    message.success('Input processed successfully!');
    setCurrentStep(1);
  };

  // Handle manual text input
  const handleManualTextSubmit = async () => {
    if (!manualText.trim()) {
      message.error('Please enter some text');
      return;
    }

    try {
      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      const formData = new FormData();
      formData.append('text', manualText);

      const response = await fetch('http://localhost:8000/api/v1/input/text', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${authData?.state?.token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Failed to process text');
      }

      const data = await response.json();
      handleInputComplete({
        text: data.text,
        inputSourceId: data.input_source_id,
        metadata: data.metadata,
      });
    } catch (error: any) {
      message.error(error.message || 'Failed to process text input');
    }
  };

  // Generate SOP using AI
  const handleGenerate = async (titleHint?: string, context?: string) => {
    if (!inputData) {
      message.error('No input data available');
      return;
    }

    setGenerating(true);
    try {
      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      const response = await fetch('http://localhost:8000/api/v1/ai/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${authData?.state?.token}`,
        },
        body: JSON.stringify({
          input_source_id: inputData.inputSourceId,
          title_hint: titleHint,
          additional_context: context,
        }),
      });

      if (!response.ok) {
        throw new Error('SOP generation failed');
      }

      const data = await response.json();
      setGeneratedSOP(data);
      message.success('SOP generated successfully!');
      setCurrentStep(2);
    } catch (error: any) {
      message.error(error.message || 'Failed to generate SOP');
    } finally {
      setGenerating(false);
    }
  };

  // Validate SOP quality
  const handleValidate = async () => {
    if (!generatedSOP) {
      message.error('No SOP to validate');
      return;
    }

    setValidating(true);
    try {
      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      const response = await fetch('http://localhost:8000/api/v1/ai/validate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${authData?.state?.token}`,
        },
        body: JSON.stringify({
          sop_id: generatedSOP.sop_id,
        }),
      });

      if (!response.ok) {
        throw new Error('Quality validation failed');
      }

      const scores = await response.json();
      setQualityScores(scores);

      if (scores.passed) {
        message.success(`Quality check passed! Score: ${(scores.overall * 100).toFixed(0)}%`);
      } else {
        message.warning(
          `Quality score ${(scores.overall * 100).toFixed(0)}% is below 90% threshold`
        );
      }
    } catch (error: any) {
      message.error(error.message || 'Failed to validate quality');
    } finally {
      setValidating(false);
    }
  };

  // Regenerate SOP with improvements
  const handleRegenerate = async () => {
    if (!generatedSOP) return;

    setRegenerating(true);
    setShowRegenerateModal(false);

    try {
      const token = localStorage.getItem('auth-storage');
      const authData = token ? JSON.parse(token) : null;

      const url = new URL(
        `http://localhost:8000/api/v1/ai/regenerate/${generatedSOP.sop_id}`
      );
      if (additionalInstructions) {
        url.searchParams.append('additional_instructions', additionalInstructions);
      }

      const response = await fetch(url.toString(), {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${authData?.state?.token}`,
        },
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Regeneration failed');
      }
      setGeneratedSOP({
        ...generatedSOP,
        content: data.content,
        word_count: data.word_count,
      });
      setQualityScores(null); // Reset scores - needs revalidation
      setAdditionalInstructions('');
      message.success('SOP regenerated successfully! Please validate again.');
    } catch (error: any) {
      message.error(error.message || 'Failed to regenerate SOP');
    } finally {
      setRegenerating(false);
    }
  };

  // Navigate to SOP details
  const handleViewSOP = () => {
    if (generatedSOP) {
      navigate(`/sops/${generatedSOP.sop_id}`);
    }
  };

  // Render input selection tabs
  const renderInputStep = () => (
    <Card>
      <Title level={4}>Choose Input Method</Title>
      <Paragraph type="secondary">
        Select how you want to provide content for your SOP. You can record voice, upload
        documents, scrape a URL, or type directly.
      </Paragraph>

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        items={[
          {
            key: 'voice',
            label: (
              <span>
                <AudioOutlined /> Voice
              </span>
            ),
            children: (
              <VoiceRecorder
                onTranscriptionComplete={handleInputComplete}
                onCancel={() => navigate('/sops')}
              />
            ),
          },
          {
            key: 'pdf',
            label: (
              <span>
                <FilePdfOutlined /> PDF
              </span>
            ),
            children: (
              <FileUpload
                fileType="pdf"
                onUploadComplete={handleInputComplete}
                onCancel={() => navigate('/sops')}
              />
            ),
          },
          {
            key: 'word',
            label: (
              <span>
                <FileWordOutlined /> Word
              </span>
            ),
            children: (
              <FileUpload
                fileType="word"
                onUploadComplete={handleInputComplete}
                onCancel={() => navigate('/sops')}
              />
            ),
          },
          {
            key: 'url',
            label: (
              <span>
                <LinkOutlined /> URL
              </span>
            ),
            children: (
              <URLInput
                onScrapingComplete={handleInputComplete}
                onCancel={() => navigate('/sops')}
              />
            ),
          },
          {
            key: 'text',
            label: (
              <span>
                <EditOutlined /> Text
              </span>
            ),
            children: (
              <div style={{ maxWidth: 600, margin: '0 auto' }}>
                <Space direction="vertical" size="large" style={{ width: '100%' }}>
                  <div>
                    <Title level={5}>Manual Text Input</Title>
                    <Text type="secondary">
                      Type or paste the content that should be converted into an SOP
                    </Text>
                  </div>

                  <TextArea
                    rows={12}
                    placeholder="Enter the content for your SOP here... You can paste notes, documentation, meeting transcripts, or any other text that should be converted into a structured SOP."
                    value={manualText}
                    onChange={(e) => setManualText(e.target.value)}
                    showCount
                    maxLength={50000}
                  />

                  <Button
                    type="primary"
                    size="large"
                    block
                    onClick={handleManualTextSubmit}
                    disabled={!manualText.trim()}
                  >
                    Process Text
                  </Button>
                </Space>
              </div>
            ),
          },
        ]}
      />
    </Card>
  );

  // Render AI generation step
  const renderGenerateStep = () => (
    <Card>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <div>
          <Title level={4}>Generate SOP with AI</Title>
          <Paragraph type="secondary">
            Our AI will analyze your input and generate a comprehensive, well-structured SOP
            using Claude Sonnet 4.5.
          </Paragraph>
        </div>

        {inputData && (
          <>
            <Alert
              message="Input Received"
              description={
                <div>
                  <Text strong>Word Count:</Text> {inputData.text.split(' ').length}
                  <br />
                  {inputData.metadata?.filename && (
                    <>
                      <Text strong>File:</Text> {inputData.metadata.filename}
                      <br />
                    </>
                  )}
                  {inputData.metadata?.url && (
                    <>
                      <Text strong>URL:</Text> {inputData.metadata.url}
                      <br />
                    </>
                  )}
                </div>
              }
              type="success"
              showIcon
            />

            <Card
              title="Input Text Preview"
              size="small"
              style={{ marginTop: 16 }}
            >
              <div
                style={{
                  maxHeight: '300px',
                  overflow: 'auto',
                  padding: '12px',
                  background: '#f5f5f5',
                  borderRadius: '4px',
                  whiteSpace: 'pre-wrap',
                  fontFamily: 'monospace',
                  fontSize: '13px',
                }}
              >
                {inputData.text}
              </div>
            </Card>
          </>
        )}

        {generating ? (
          <div style={{ textAlign: 'center', padding: '40px 0' }}>
            <Spin size="large" />
            <div style={{ marginTop: 16 }}>
              <Text strong>Generating SOP with Claude Sonnet 4.5...</Text>
              <br />
              <Text type="secondary">This may take 30-60 seconds</Text>
            </div>
          </div>
        ) : generatedSOP ? (
          <Alert
            message="SOP Generated Successfully!"
            description={
              <div>
                <Text strong>Title:</Text> {generatedSOP.title}
                <br />
                <Text strong>Word Count:</Text> {generatedSOP.word_count}
                <br />
                <Text strong>Estimated Chunks:</Text> {generatedSOP.estimated_chunks}
                <br />
                {generatedSOP.tokens_used && (
                  <>
                    <Text strong>Tokens Used:</Text> {generatedSOP.tokens_used}
                  </>
                )}
              </div>
            }
            type="success"
            showIcon
          />
        ) : (
          <Button
            type="primary"
            size="large"
            icon={<RocketOutlined />}
            onClick={() => handleGenerate()}
            block
          >
            Generate SOP with AI
          </Button>
        )}

        {generatedSOP && (
          <>
            <Divider>Generated Content Preview</Divider>
            <div
              style={{
                background: '#f5f5f5',
                padding: '16px',
                borderRadius: '8px',
                maxHeight: '400px',
                overflow: 'auto',
              }}
            >
              <ReactMarkdown>{generatedSOP.content}</ReactMarkdown>
            </div>
          </>
        )}

        <Space style={{ width: '100%', justifyContent: 'space-between' }}>
          <Button icon={<ArrowLeftOutlined />} onClick={() => setCurrentStep(0)}>
            Back to Input
          </Button>
          {generatedSOP && (
            <Button
              type="primary"
              icon={<CheckCircleOutlined />}
              onClick={() => setCurrentStep(2)}
            >
              Proceed to Validation
            </Button>
          )}
        </Space>
      </Space>
    </Card>
  );

  // Render quality validation step
  const renderValidateStep = () => (
    <Card>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        <div>
          <Title level={4}>Quality Validation</Title>
          <Paragraph type="secondary">
            Validate your SOP against 5 quality dimensions. A score of 90% or higher is
            required to pass.
          </Paragraph>
        </div>

        {!qualityScores ? (
          <Button
            type="primary"
            size="large"
            icon={<CheckCircleOutlined />}
            onClick={handleValidate}
            loading={validating}
            block
          >
            {validating ? 'Validating Quality...' : 'Validate SOP Quality'}
          </Button>
        ) : (
          <>
            <Alert
              message={
                qualityScores.passed
                  ? 'Quality Check Passed!'
                  : 'Quality Below Threshold'
              }
              description={
                <div>
                  <Text strong>Overall Score:</Text>{' '}
                  {(qualityScores.overall * 100).toFixed(0)}% (Threshold: 90%)
                  <br />
                  {qualityScores.passed ? (
                    <Text type="success">
                      This SOP meets the quality standards and is ready to publish.
                    </Text>
                  ) : (
                    <Text type="warning">
                      Consider regenerating with improvements to reach 90% threshold.
                    </Text>
                  )}
                </div>
              }
              type={qualityScores.passed ? 'success' : 'warning'}
              showIcon
            />

            <Divider>Quality Dimensions</Divider>

            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              {/* Completeness */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text strong>
                    Completeness{' '}
                    <Text type="secondary">(Weight: {qualityScores.completeness.weight * 100}%)</Text>
                  </Text>
                  <Tag
                    color={
                      qualityScores.completeness.score >= 0.9
                        ? 'success'
                        : qualityScores.completeness.score >= 0.8
                        ? 'warning'
                        : 'error'
                    }
                  >
                    {(qualityScores.completeness.score * 100).toFixed(0)}%
                  </Tag>
                </div>
                <Progress
                  percent={qualityScores.completeness.score * 100}
                  status={qualityScores.completeness.score >= 0.9 ? 'success' : 'normal'}
                  showInfo={false}
                />
                <Text type="secondary" style={{ fontSize: '12px' }}>
                  {qualityScores.completeness.feedback}
                </Text>
              </div>

              {/* Clarity */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text strong>
                    Clarity{' '}
                    <Text type="secondary">(Weight: {qualityScores.clarity.weight * 100}%)</Text>
                  </Text>
                  <Tag
                    color={
                      qualityScores.clarity.score >= 0.9
                        ? 'success'
                        : qualityScores.clarity.score >= 0.8
                        ? 'warning'
                        : 'error'
                    }
                  >
                    {(qualityScores.clarity.score * 100).toFixed(0)}%
                  </Tag>
                </div>
                <Progress
                  percent={qualityScores.clarity.score * 100}
                  status={qualityScores.clarity.score >= 0.9 ? 'success' : 'normal'}
                  showInfo={false}
                />
                <Text type="secondary" style={{ fontSize: '12px' }}>
                  {qualityScores.clarity.feedback}
                </Text>
              </div>

              {/* Actionability */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text strong>
                    Actionability{' '}
                    <Text type="secondary">(Weight: {qualityScores.actionability.weight * 100}%)</Text>
                  </Text>
                  <Tag
                    color={
                      qualityScores.actionability.score >= 0.9
                        ? 'success'
                        : qualityScores.actionability.score >= 0.8
                        ? 'warning'
                        : 'error'
                    }
                  >
                    {(qualityScores.actionability.score * 100).toFixed(0)}%
                  </Tag>
                </div>
                <Progress
                  percent={qualityScores.actionability.score * 100}
                  status={qualityScores.actionability.score >= 0.9 ? 'success' : 'normal'}
                  showInfo={false}
                />
                <Text type="secondary" style={{ fontSize: '12px' }}>
                  {qualityScores.actionability.feedback}
                </Text>
              </div>

              {/* Structure */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text strong>
                    Structure{' '}
                    <Text type="secondary">(Weight: {qualityScores.structure.weight * 100}%)</Text>
                  </Text>
                  <Tag
                    color={
                      qualityScores.structure.score >= 0.9
                        ? 'success'
                        : qualityScores.structure.score >= 0.8
                        ? 'warning'
                        : 'error'
                    }
                  >
                    {(qualityScores.structure.score * 100).toFixed(0)}%
                  </Tag>
                </div>
                <Progress
                  percent={qualityScores.structure.score * 100}
                  status={qualityScores.structure.score >= 0.9 ? 'success' : 'normal'}
                  showInfo={false}
                />
                <Text type="secondary" style={{ fontSize: '12px' }}>
                  {qualityScores.structure.feedback}
                </Text>
              </div>

              {/* Grammar */}
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Text strong>
                    Grammar{' '}
                    <Text type="secondary">(Weight: {qualityScores.grammar.weight * 100}%)</Text>
                  </Text>
                  <Tag
                    color={
                      qualityScores.grammar.score >= 0.9
                        ? 'success'
                        : qualityScores.grammar.score >= 0.8
                        ? 'warning'
                        : 'error'
                    }
                  >
                    {(qualityScores.grammar.score * 100).toFixed(0)}%
                  </Tag>
                </div>
                <Progress
                  percent={qualityScores.grammar.score * 100}
                  status={qualityScores.grammar.score >= 0.9 ? 'success' : 'normal'}
                  showInfo={false}
                />
                <Text type="secondary" style={{ fontSize: '12px' }}>
                  {qualityScores.grammar.feedback}
                </Text>
              </div>
            </Space>

            {qualityScores.suggestions.length > 0 && (
              <>
                <Divider>Suggestions for Improvement</Divider>
                <ul>
                  {qualityScores.suggestions.map((suggestion, index) => (
                    <li key={index}>
                      <Text>{suggestion}</Text>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </>
        )}

        <Divider />

        <Space style={{ width: '100%', justifyContent: 'space-between' }}>
          <Button icon={<ArrowLeftOutlined />} onClick={() => setCurrentStep(1)}>
            Back to Generate
          </Button>
          <Space>
            {qualityScores && !qualityScores.passed && (
              <Button
                icon={<ReloadOutlined />}
                onClick={() => setShowRegenerateModal(true)}
                loading={regenerating}
              >
                Regenerate
              </Button>
            )}
            <Button type="primary" icon={<SaveOutlined />} onClick={handleViewSOP}>
              View SOP Details
            </Button>
          </Space>
        </Space>
      </Space>
    </Card>
  );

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
          Create New SOP
        </Title>
        <Button onClick={() => navigate('/sops')}>Cancel</Button>
      </Header>

      <Content style={{ padding: '24px' }}>
        <div style={{ maxWidth: 1200, margin: '0 auto' }}>
          {/* Progress Steps */}
          <Card style={{ marginBottom: 24 }}>
            <Steps current={currentStep} items={steps} />
          </Card>

          {/* Step Content */}
          {currentStep === 0 && renderInputStep()}
          {currentStep === 1 && renderGenerateStep()}
          {currentStep === 2 && renderValidateStep()}
        </div>
      </Content>

      {/* Regenerate Modal */}
      <Modal
        title="Regenerate SOP with AI Recommendations"
        open={showRegenerateModal}
        onOk={handleRegenerate}
        onCancel={() => setShowRegenerateModal(false)}
        okText="Regenerate"
        okButtonProps={{ loading: regenerating }}
        width={700}
      >
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          {qualityScores && qualityScores.suggestions && qualityScores.suggestions.length > 0 && (
            <>
              <Alert
                message="AI-Generated Improvement Suggestions"
                description="Based on quality analysis, here are recommended improvements:"
                type="info"
                showIcon
              />
              <Card size="small" style={{ background: '#f9f9f9' }}>
                <Space direction="vertical" size="small" style={{ width: '100%' }}>
                  {qualityScores.suggestions.map((suggestion, index) => (
                    <div
                      key={index}
                      style={{
                        padding: '8px 12px',
                        background: '#fff',
                        borderRadius: '4px',
                        border: '1px solid #e8e8e8',
                        cursor: 'pointer',
                      }}
                      onClick={() => {
                        const current = additionalInstructions;
                        const newText = current
                          ? `${current}\n- ${suggestion}`
                          : `- ${suggestion}`;
                        setAdditionalInstructions(newText);
                      }}
                    >
                      <Text>
                        <CheckCircleOutlined style={{ color: '#1890ff', marginRight: 8 }} />
                        {suggestion}
                      </Text>
                      <Text type="secondary" style={{ fontSize: '11px', marginLeft: 24 }}>
                        (Click to add)
                      </Text>
                    </div>
                  ))}
                </Space>
              </Card>
              <Divider style={{ margin: '12px 0' }} />
            </>
          )}

          <div>
            <Text strong>Additional Instructions:</Text>
            <Text type="secondary" style={{ display: 'block', fontSize: '12px', marginBottom: 8 }}>
              Provide specific instructions or click suggestions above to add them
            </Text>
            <TextArea
              rows={6}
              placeholder="Example: Add more detailed safety warnings, include troubleshooting section, use more specific technical terms..."
              value={additionalInstructions}
              onChange={(e) => setAdditionalInstructions(e.target.value)}
            />
          </div>

          <Alert
            message="Note"
            description="The AI will regenerate the SOP incorporating your instructions. You'll need to validate quality again after regeneration."
            type="warning"
            showIcon
          />
        </Space>
      </Modal>
    </Layout>
  );
};

export default CreateSOP;
