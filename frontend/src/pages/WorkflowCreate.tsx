import React, { useState, useEffect } from 'react';
import {
  Card,
  Button,
  Space,
  Typography,
  message,
  Tabs,
  Upload,
  Input,
  Form,
  Divider,
  Alert,
  Modal,
  Checkbox,
} from 'antd';
import {
  FileTextOutlined,
  CloudUploadOutlined,
  FileAddOutlined,
  AudioOutlined,
  FilePdfOutlined,
  FileWordOutlined,
  LinkOutlined,
  CheckCircleOutlined,
  RobotOutlined,
} from '@ant-design/icons';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { WorkflowTracker } from '../components/WorkflowTracker';
import type { WorkflowStep } from '../components/WorkflowTracker';
import VoiceRecorder from '../components/VoiceRecorder';
import api from '../services/api';
import { sopService } from '../services/sopService';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;
const { Dragger } = Upload;

interface InputSourceResponse {
  id: number;
  input_type: string;
  raw_content?: string;
  transcription?: string;
  metadata?: any;
}

interface SOPResponse {
  id: number;
  title: string;
  content: string;
  quality_score?: number | null;
  quality_scores?: any;
  passed_quality_check?: boolean;
  is_published_to_rag: boolean;
  word_count?: number | null;
}

const WorkflowCreate: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [inputSourceId, setInputSourceId] = useState<number | null>(null);
  const [sopId, setSopId] = useState<number | null>(null);
  const [sopData, setSopData] = useState<SOPResponse | null>(null);
  const [validationResults, setValidationResults] = useState<any>(null);
  const [activeTab, setActiveTab] = useState('voice');
  const [showLiveRecorder, setShowLiveRecorder] = useState(false);
  const [isResuming, setIsResuming] = useState(false);
  const [showRegenerateModal, setShowRegenerateModal] = useState(false);
  const [selectedSuggestions, setSelectedSuggestions] = useState<number[]>([]);
  const [customInstructions, setCustomInstructions] = useState('');

  const [steps, setSteps] = useState<WorkflowStep[]>([
    { title: 'Upload Input', description: 'Choose your input source', status: 'wait' },
    { title: 'AI Generation', description: 'Generating SOP content', status: 'wait' },
    { title: 'Quality Validation', description: 'Validating SOP quality', status: 'wait' },
    { title: 'RAG Ingestion', description: 'Publishing to knowledge base', status: 'wait' },
    { title: 'Ready to Query', description: 'SOP available in Knowledge Bot', status: 'wait' },
  ]);

  const updateStep = (stepIndex: number, updates: Partial<WorkflowStep>) => {
    setSteps((prev) =>
      prev.map((step, idx) => (idx === stepIndex ? { ...step, ...updates } : step))
    );
  };


  // Handle workflow resumption from URL parameters
  useEffect(() => {
    const sopIdParam = searchParams.get('sopId');
    const resumeStepParam = searchParams.get('resumeStep');

    if (sopIdParam && resumeStepParam && !isResuming) {
      setIsResuming(true);
      const resumeSopId = parseInt(sopIdParam);
      const resumeStep = parseInt(resumeStepParam);

      // Load existing SOP data
      const loadExistingSOP = async () => {
        try {
          setLoading(true);
          const existingSOP = await sopService.getSOP(resumeSopId);

          // Set state with existing data
          setSopId(existingSOP.id);
          setSopData(existingSOP);

          // Check if SOP is already published to RAG
          if (existingSOP.is_published_to_rag) {
            // Mark ALL steps as complete if already published
            const updatedSteps = steps.map(step => ({ ...step, status: 'finish' as const }));
            setSteps(updatedSteps);
            setCurrentStep(4); // Final step (Ready to Query)

            // Load quality scores if available
            if (existingSOP.quality_scores) {
              setValidationResults(existingSOP.quality_scores);
            }

            message.success('SOP is already published to Knowledge Bot');
          } else {
            // Mark completed steps as 'finish' (all steps before resumeStep)
            const updatedSteps = [...steps];
            for (let i = 0; i < resumeStep && i < updatedSteps.length; i++) {
              updatedSteps[i] = { ...updatedSteps[i], status: 'finish' };
            }
            setSteps(updatedSteps);

            // Set current step to resume from
            setCurrentStep(resumeStep);

            // Load quality scores if validation was completed
            if (resumeStep >= 2 && existingSOP.quality_scores) {
              setValidationResults(existingSOP.quality_scores);
            }

            message.info(`Resuming workflow at step ${resumeStep + 1}`);
          }
        } catch (error: any) {
          message.error('Failed to load workflow state');
          console.error('Resume workflow error:', error);
          navigate('/dashboard');
        } finally {
          setLoading(false);
        }
      };

      loadExistingSOP();
    }
  }, [searchParams, isResuming, navigate]);

  const handleVoiceUpload = async (file: File) => {
    setLoading(true);
    updateStep(0, { status: 'process', progress: 10 });

    const formData = new FormData();
    formData.append('audio_file', file);

    try {
      const response = await api.post('/input/voice', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent: any) => {
          const progress = progressEvent.total
            ? Math.round((progressEvent.loaded * 100) / progressEvent.total)
            : 0;
          updateStep(0, { progress });
        },
      });

      setInputSourceId(response.data.input_source_id);
      updateStep(0, { status: 'finish', metadata: { type: 'Voice', duration: response.data.duration } });
      message.success('Voice input uploaded successfully!');
      setCurrentStep(1);
      return response.data;
    } catch (error: any) {
      updateStep(0, { status: 'error', error: error.response?.data?.detail || 'Upload failed' });
      message.error('Failed to upload voice input');
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const handleLiveRecordingComplete = (data: { text: string; inputSourceId: number; metadata?: any }) => {
    setInputSourceId(data.inputSourceId);
    updateStep(0, {
      status: 'finish',
      metadata: {
        type: 'Live Voice Recording',
        duration: data.metadata?.duration,
        wordCount: data.metadata?.wordCount
      }
    });
    message.success('Voice transcribed successfully!');
    setShowLiveRecorder(false);
    setCurrentStep(1);
  };

  const handlePDFUpload = async (file: File) => {
    setLoading(true);
    updateStep(0, { status: 'process', progress: 10 });

    const formData = new FormData();
    formData.append('pdf_file', file);

    try {
      const response = await api.post('/input/pdf', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent: any) => {
          const progress = progressEvent.total
            ? Math.round((progressEvent.loaded * 100) / progressEvent.total)
            : 0;
          updateStep(0, { progress });
        },
      });

      setInputSourceId(response.data.input_source_id);
      updateStep(0, { status: 'finish', metadata: { type: 'PDF', pages: response.data.metadata?.pages } });
      message.success('PDF uploaded successfully!');
      setCurrentStep(1);
      return response.data;
    } catch (error: any) {
      updateStep(0, { status: 'error', error: error.response?.data?.detail || 'Upload failed' });
      message.error('Failed to upload PDF');
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const handleWordUpload = async (file: File) => {
    setLoading(true);
    updateStep(0, { status: 'process', progress: 10 });

    const formData = new FormData();
    formData.append('word_file', file);

    try {
      const response = await api.post('/input/word', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent: any) => {
          const progress = progressEvent.total
            ? Math.round((progressEvent.loaded * 100) / progressEvent.total)
            : 0;
          updateStep(0, { progress });
        },
      });

      setInputSourceId(response.data.input_source_id);
      updateStep(0, { status: 'finish', metadata: { type: 'Word Document' } });
      message.success('Word document uploaded successfully!');
      setCurrentStep(1);
      return response.data;
    } catch (error: any) {
      updateStep(0, { status: 'error', error: error.response?.data?.detail || 'Upload failed' });
      message.error('Failed to upload Word document');
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const handleURLSubmit = async (values: { url: string }) => {
    setLoading(true);
    updateStep(0, { status: 'process', progress: 50 });

    try {
      const formData = new FormData();
      formData.append('url', values.url);

      const response = await api.post('/input/url', formData);

      setInputSourceId(response.data.input_source_id);
      updateStep(0, { status: 'finish', metadata: { type: 'URL', url: values.url } });
      message.success('URL content fetched successfully!');
      setCurrentStep(1);
      return response.data;
    } catch (error: any) {
      updateStep(0, { status: 'error', error: error.response?.data?.detail || 'Failed to fetch URL' });
      message.error('Failed to fetch URL content');
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const handleTextSubmit = async (values: { text: string; title: string }) => {
    setLoading(true);
    updateStep(0, { status: 'process', progress: 50 });

    try {
      const formData = new FormData();
      formData.append('text', values.text);

      const response = await api.post('/input/text', formData);

      setInputSourceId(response.data.input_source_id);
      updateStep(0, { status: 'finish', metadata: { type: 'Text', words: values.text.split(' ').length } });
      message.success('Text input submitted successfully!');
      setCurrentStep(1);
      return response.data;
    } catch (error: any) {
      updateStep(0, { status: 'error', error: error.response?.data?.detail || 'Failed to submit text' });
      message.error('Failed to submit text');
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateSOP = async () => {
    if (!inputSourceId) {
      message.error('Please upload input first');
      return;
    }

    setLoading(true);
    updateStep(1, { status: 'process', progress: 0 });

    try {
      const response = await api.post('/ai/generate', {
        input_source_id: inputSourceId,
        additional_context: 'Generate a comprehensive and well-structured SOP',
      });

      const sopIdValue = response.data.id || response.data.sop_id;
      setSopId(sopIdValue);
      setSopData(response.data);
      updateStep(1, { status: 'finish', metadata: { sopId: sopIdValue, words: response.data.word_count } });
      message.success('SOP generated successfully!');
      setCurrentStep(2);

      // Note: Backend already sets workflow_step=1 when creating SOP
    } catch (error: any) {
      updateStep(1, { status: 'error', error: error.response?.data?.detail || 'Generation failed' });
      message.error('Failed to generate SOP');
    } finally {
      setLoading(false);
    }
  };

  const handleValidate = async () => {
    console.log('Validate clicked, sopId:', sopId, 'sopData:', sopData);
    if (!sopId) {
      message.error('No SOP to validate');
      return;
    }

    setLoading(true);
    updateStep(2, { status: 'process', progress: 0 });

    try {
      const response = await api.post('/ai/validate', { sop_id: sopId });

      setValidationResults(response.data);
      const score = Math.round(response.data.overall * 100);
      updateStep(2, {
        status: 'finish',
        metadata: { score: `${score}%`, passed: response.data.passed },
      });

      if (response.data.passed) {
        message.success(`Validation complete! Score: ${score}%`);
        setCurrentStep(3);
      } else {
        message.warning(`Quality score ${score}% is below 90% threshold. Please regenerate the SOP.`);
        // Stay on step 2 to allow regeneration
      }

      // Note: Backend sets workflow_step=2 when validation completes
    } catch (error: any) {
      updateStep(2, { status: 'error', error: error.response?.data?.detail || 'Validation failed' });
      message.error('Failed to validate SOP');
    } finally {
      setLoading(false);
    }
  };

  const handlePublishToRAG = async () => {
    if (!sopId) {
      message.error('No SOP to publish');
      return;
    }

    setLoading(true);
    updateStep(3, { status: 'process', progress: 0 });

    try {
      const response = await api.post(`/rag/publish/${sopId}`, {});

      updateStep(3, {
        status: 'finish',
        metadata: { chunks: response.data.chunks_created, vectors: response.data.vectors_uploaded },
      });
      updateStep(4, { status: 'finish' });
      message.success('SOP published to RAG successfully!');
      setCurrentStep(4);

      // Note: Backend sets workflow_step=4 and workflow_completed=true when publishing completes
    } catch (error: any) {
      updateStep(3, { status: 'error', error: error.response?.data?.detail || 'Publishing failed' });
      message.error('Failed to publish to RAG');
    } finally {
      setLoading(false);
    }
  };

  const handleOpenRegenerateModal = () => {
    if (!sopId) return;
    // Pre-select all suggestions
    if (validationResults?.suggestions) {
      setSelectedSuggestions(validationResults.suggestions.map((_: any, idx: number) => idx));
    }
    setShowRegenerateModal(true);
  };

  const handleRegenerateConfirm = async () => {
    if (!sopId) return;

    setShowRegenerateModal(false);
    setLoading(true);
    updateStep(1, { status: 'process' });

    try {
      // Build instructions from selected suggestions and custom text
      let instructions = '';

      if (selectedSuggestions.length > 0 && validationResults?.suggestions) {
        const selected = selectedSuggestions.map((idx) => validationResults.suggestions[idx]);
        instructions += `Please address the following feedback:\n${selected.join('\n')}`;
      }

      if (customInstructions.trim()) {
        if (instructions) instructions += '\n\n';
        instructions += `Additional instructions:\n${customInstructions.trim()}`;
      }

      if (!instructions) {
        instructions = 'Improve overall quality and completeness';
      }

      await api.post(`/ai/regenerate/${sopId}`, {}, {
        params: { additional_instructions: instructions },
      });

      // Reload the updated SOP content
      const updatedSOP = await sopService.getSOP(sopId);
      setSopData(updatedSOP);

      // Clear validation results so user needs to validate again
      setValidationResults(null);
      setCustomInstructions('');
      setSelectedSuggestions([]);

      // Update workflow steps
      updateStep(1, { status: 'finish' });
      updateStep(2, { status: 'wait' });
      updateStep(3, { status: 'wait' });
      updateStep(4, { status: 'wait' });
      setCurrentStep(2);

      message.success('SOP regenerated successfully! Please validate the new content.');
    } catch (error: any) {
      updateStep(1, { status: 'error', error: error.response?.data?.detail || 'Regeneration failed' });
      message.error(error.response?.data?.detail || 'Failed to regenerate SOP');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleSuggestion = (index: number) => {
    setSelectedSuggestions((prev) =>
      prev.includes(index) ? prev.filter((i) => i !== index) : [...prev, index]
    );
  };

  const renderInputUpload = () => {
    const tabs = [
      {
        key: 'voice',
        label: (
          <span>
            <AudioOutlined /> Voice
          </span>
        ),
        children: showLiveRecorder ? (
          <VoiceRecorder
            onTranscriptionComplete={handleLiveRecordingComplete}
            onCancel={() => setShowLiveRecorder(false)}
          />
        ) : (
          <Space direction="vertical" size="large" style={{ width: '100%' }}>
            <Button
              type="primary"
              size="large"
              block
              icon={<AudioOutlined />}
              onClick={() => setShowLiveRecorder(true)}
              disabled={loading || inputSourceId !== null}
            >
              🎙️ Record Live Audio (with Transcription)
            </Button>
            <Divider>OR</Divider>
            <Dragger
              name="file"
              accept=".mp3,.wav,.m4a,.webm"
              beforeUpload={(file) => {
                handleVoiceUpload(file);
                return false;
              }}
              showUploadList={false}
              disabled={loading || inputSourceId !== null}
            >
              <p className="ant-upload-drag-icon">
                <AudioOutlined />
              </p>
              <p className="ant-upload-text">Click or drag audio file to upload</p>
              <p className="ant-upload-hint">Supports: MP3, WAV, M4A, WebM (Max 25MB)</p>
            </Dragger>
          </Space>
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
          <Dragger
            name="file"
            accept=".pdf"
            beforeUpload={(file) => {
              handlePDFUpload(file);
              return false;
            }}
            showUploadList={false}
            disabled={loading || inputSourceId !== null}
          >
            <p className="ant-upload-drag-icon">
              <FilePdfOutlined />
            </p>
            <p className="ant-upload-text">Click or drag PDF file to upload</p>
            <p className="ant-upload-hint">Max size: 50MB</p>
          </Dragger>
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
          <Dragger
            name="file"
            accept=".docx"
            beforeUpload={(file) => {
              handleWordUpload(file);
              return false;
            }}
            showUploadList={false}
            disabled={loading || inputSourceId !== null}
          >
            <p className="ant-upload-drag-icon">
              <FileWordOutlined />
            </p>
            <p className="ant-upload-text">Click or drag Word document to upload</p>
            <p className="ant-upload-hint">Supports: .docx (Max 50MB)</p>
          </Dragger>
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
          <Form onFinish={handleURLSubmit} layout="vertical">
            <Form.Item
              label="Enter URL"
              name="url"
              rules={[
                { required: true, message: 'Please enter a URL' },
                { type: 'url', message: 'Please enter a valid URL' },
              ]}
            >
              <Input placeholder="https://example.com/sop-document" disabled={loading || inputSourceId !== null} />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} disabled={inputSourceId !== null}>
              Fetch Content
            </Button>
          </Form>
        ),
      },
      {
        key: 'text',
        label: (
          <span>
            <FileTextOutlined /> Text
          </span>
        ),
        children: (
          <Form onFinish={handleTextSubmit} layout="vertical">
            <Form.Item
              label="Title"
              name="title"
              rules={[{ required: true, message: 'Please enter a title' }]}
            >
              <Input placeholder="SOP Title" disabled={loading || inputSourceId !== null} />
            </Form.Item>
            <Form.Item
              label="Content"
              name="text"
              rules={[{ required: true, message: 'Please enter content' }]}
            >
              <TextArea
                rows={10}
                placeholder="Enter your SOP content or description..."
                disabled={loading || inputSourceId !== null}
              />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} disabled={inputSourceId !== null}>
              Submit Text
            </Button>
          </Form>
        ),
      },
    ];

    return (
      <Card title="Step 1: Upload Input Source">
        <Tabs activeKey={activeTab} onChange={setActiveTab} items={tabs} />
      </Card>
    );
  };

  return (
    <div style={{ padding: '24px' }}>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Header */}
        <div>
          <Button onClick={() => navigate('/dashboard')}>← Back to Dashboard</Button>
          <Title level={2} style={{ marginTop: 16 }}>
            <FileAddOutlined /> Workflow 1: Create SOP from Scratch
          </Title>
          <Paragraph>Complete AI-powered workflow from input to knowledge base</Paragraph>
        </div>

        {/* Workflow Tracker */}
        <WorkflowTracker steps={steps} currentStep={currentStep} title="Workflow Progress" />

        {/* Step 1: Upload Input */}
        {currentStep === 0 && renderInputUpload()}

        {/* Step 2: Generate SOP */}
        {currentStep === 1 && (
          <Card
            title="Step 2: AI Generation"
            extra={
              <Button type="primary" icon={<RobotOutlined />} onClick={handleGenerateSOP} loading={loading}>
                Generate SOP
              </Button>
            }
          >
            <Alert
              message="Ready to Generate"
              description="Our AI will analyze your input and generate a comprehensive, well-structured SOP document."
              type="info"
              showIcon
            />
          </Card>
        )}

        {/* Step 3: Validation */}
        {currentStep === 2 && sopData && (
          <Card
            title="Step 3: Quality Validation"
            extra={
              <Space>
                <Button onClick={handleOpenRegenerateModal} disabled={loading}>
                  Regenerate
                </Button>
                <Button
                  type="primary"
                  icon={<CheckCircleOutlined />}
                  onClick={() => {
                    console.log('Button clicked directly!');
                    handleValidate();
                  }}
                  loading={loading}
                >
                  Validate Quality
                </Button>
              </Space>
            }
          >
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              <div>
                <Text strong>SOP Title:</Text> {sopData.title}
              </div>
              <div>
                <Text strong>Word Count:</Text> {sopData.word_count || steps[1]?.metadata?.words || 'N/A'}
              </div>

              <div>
                <Button type="default" onClick={() => navigate(`/sops/${sopId}`)}>
                  View Full SOP
                </Button>
              </div>

              {/* Show validation results if available */}
              {validationResults && (
                <>
                  <Divider />
                  <Alert
                    message={`Quality Score: ${Math.round(validationResults.overall * 100)}%`}
                    description={
                      validationResults.passed
                        ? 'SOP meets quality standards! You can proceed to publish.'
                        : 'SOP quality is below 90% threshold. Review the content and suggestions below, then regenerate for improvements.'
                    }
                    type={validationResults.passed ? 'success' : 'warning'}
                    showIcon
                  />
                  {validationResults.suggestions && validationResults.suggestions.length > 0 && (
                    <div>
                      <Text strong>Suggestions for Improvement:</Text>
                      <ul>
                        {validationResults.suggestions.map((suggestion: string, idx: number) => (
                          <li key={idx}>{suggestion}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <Divider>SOP Content Preview</Divider>
                  <div
                    style={{
                      background: '#fafafa',
                      padding: '16px',
                      borderRadius: '8px',
                      maxHeight: '400px',
                      overflowY: 'auto',
                      border: '1px solid #d9d9d9',
                    }}
                  >
                    <div dangerouslySetInnerHTML={{ __html: sopData.content.replace(/\n/g, '<br/>') }} />
                  </div>

                  <Space style={{ marginTop: 16 }}>
                    <Button onClick={() => navigate(`/sops/${sopId}/edit`)}>
                      Edit SOP Content
                    </Button>
                    {validationResults.passed && (
                      <Button type="primary" onClick={() => setCurrentStep(3)}>
                        Proceed to Publish
                      </Button>
                    )}
                  </Space>
                </>
              )}
            </Space>
          </Card>
        )}

        {/* Step 4: Publish to RAG */}
        {currentStep === 3 && validationResults && (
          <Card
            title="Step 4: Publish to Knowledge Base"
            extra={
              <Space>
                {!validationResults.passed && (
                  <Button onClick={() => setCurrentStep(2)}>
                    Back to Validation
                  </Button>
                )}
                <Button
                  type="primary"
                  icon={<CloudUploadOutlined />}
                  onClick={handlePublishToRAG}
                  loading={loading}
                  disabled={!validationResults.passed && validationResults.overall < 0.9}
                >
                  Publish to RAG
                </Button>
              </Space>
            }
          >
            <Space direction="vertical" size="middle" style={{ width: '100%' }}>
              <Alert
                message={`Quality Score: ${Math.round(validationResults.overall * 100)}%`}
                description={
                  validationResults.passed
                    ? 'SOP meets quality standards and is ready for publishing!'
                    : 'SOP needs improvement before publishing. Consider regenerating with suggestions.'
                }
                type={validationResults.passed ? 'success' : 'warning'}
                showIcon
              />
              {validationResults.suggestions && validationResults.suggestions.length > 0 && (
                <div>
                  <Text strong>Suggestions:</Text>
                  <ul>
                    {validationResults.suggestions.map((suggestion: string, idx: number) => (
                      <li key={idx}>{suggestion}</li>
                    ))}
                  </ul>
                </div>
              )}
            </Space>
          </Card>
        )}

        {/* Step 5: Complete */}
        {currentStep === 4 && (
          <Card title="🎉 Workflow Complete!">
            <Space direction="vertical" size="large" style={{ width: '100%' }}>
              <Alert
                message="SOP Successfully Published"
                description="Your SOP is now available in the Knowledge Bot and ready to answer queries!"
                type="success"
                showIcon
                icon={<CheckCircleOutlined />}
              />
              <Space>
                <Button type="primary" icon={<RobotOutlined />} onClick={() => navigate('/bot-interaction')}>
                  Try Knowledge Bot
                </Button>
                <Button onClick={() => navigate(`/sops/${sopId}`)}>View SOP</Button>
                <Button onClick={() => navigate('/dashboard')}>Back to Dashboard</Button>
              </Space>
            </Space>
          </Card>
        )}
      </Space>

      {/* Regenerate Modal */}
      <Modal
        title="Regenerate SOP with AI"
        open={showRegenerateModal}
        onOk={handleRegenerateConfirm}
        onCancel={() => {
          setShowRegenerateModal(false);
          setCustomInstructions('');
        }}
        width={700}
        okText="Regenerate"
        okButtonProps={{ loading }}
      >
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <Alert
            message="AI will regenerate your SOP based on selected feedback"
            description="Select the suggestions you want AI to address, or add your own custom instructions. Any manual edits will be lost."
            type="info"
            showIcon
          />

          {validationResults?.suggestions && validationResults.suggestions.length > 0 && (
            <div>
              <Text strong style={{ fontSize: 16 }}>AI Quality Suggestions:</Text>
              <Divider style={{ margin: '12px 0' }} />
              <Space direction="vertical" size="small" style={{ width: '100%' }}>
                {validationResults.suggestions.map((suggestion: string, idx: number) => (
                  <Checkbox
                    key={idx}
                    checked={selectedSuggestions.includes(idx)}
                    onChange={() => handleToggleSuggestion(idx)}
                  >
                    {suggestion}
                  </Checkbox>
                ))}
              </Space>
            </div>
          )}

          <div>
            <Text strong style={{ fontSize: 16 }}>Custom Instructions (Optional):</Text>
            <Divider style={{ margin: '12px 0' }} />
            <TextArea
              rows={4}
              placeholder="Add any additional instructions for the AI to improve your SOP..."
              value={customInstructions}
              onChange={(e) => setCustomInstructions(e.target.value)}
            />
          </div>
        </Space>
      </Modal>
    </div>
  );
};

export default WorkflowCreate;
