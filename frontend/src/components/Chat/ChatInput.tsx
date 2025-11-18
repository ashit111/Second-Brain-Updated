import { useState, useRef, useEffect } from 'react';
import { Input, Button, message, Modal, Space, Typography, Progress, Spin } from 'antd';
import { SendOutlined, AudioOutlined, StopOutlined } from '@ant-design/icons';
import './ChatInput.css';

const { TextArea } = Input;
const { Text } = Typography;

interface ChatInputProps {
  onSubmit: (query: string, images?: string[]) => void;
  isLoading: boolean;
  placeholder?: string;
}

export const ChatInput: React.FC<ChatInputProps> = ({
  onSubmit,
  isLoading,
  placeholder = 'Ask me anything about your knowledge base...',
}) => {
  const [query, setQuery] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [showRecordingModal, setShowRecordingModal] = useState(false);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const recordingTimeRef = useRef<number>(0);

  // Cleanup on unmount ONLY
  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
      if (mediaRecorderRef.current) {
        mediaRecorderRef.current.stop();
      }
    };
  }, []); // Empty deps - only run on mount/unmount

  const handleSubmit = () => {
    if (query.trim() && !isLoading) {
      onSubmit(query.trim());
      setQuery('');
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  };

  const startRecording = async () => {
    try {
      // Clear any existing timer first
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

      // Try to use a compatible audio format
      let mimeType = 'audio/webm;codecs=opus';
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = 'audio/webm';
      }
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = 'audio/mp4';
      }
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = ''; // Use browser default
      }

      const options = mimeType ? { mimeType } : undefined;
      const mediaRecorder = new MediaRecorder(stream, options);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        const actualMimeType = mediaRecorder.mimeType || 'audio/webm';
        const blob = new Blob(audioChunksRef.current, { type: actualMimeType });

        // Stop all tracks
        stream.getTracks().forEach((track) => track.stop());

        // Auto-transcribe after stopping
        transcribeAudio(blob);
      };

      // Set initial states BEFORE starting recorder
      setRecordingTime(0);
      recordingTimeRef.current = 0;
      setIsRecording(true);
      setShowRecordingModal(true);

      // Start the MediaRecorder
      mediaRecorder.start();

      // Start timer for recording duration display
      const startTime = Date.now();
      timerRef.current = window.setInterval(() => {
        const elapsed = Math.floor((Date.now() - startTime) / 1000);
        recordingTimeRef.current = elapsed;
        setRecordingTime(elapsed);
      }, 100); // Update every 100ms for smoother display

      message.success('Recording started. Speak now...');
    } catch (error) {
      message.error('Failed to access microphone. Please check permissions.');
      console.error('Error accessing microphone:', error);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);

      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
      recordingTimeRef.current = 0;
    }
  };

  const transcribeAudio = async (blob: Blob) => {
    setIsTranscribing(true);

    try {
      const formData = new FormData();
      formData.append('audio_file', blob, 'recording.webm');

      const authStorage = localStorage.getItem('auth-storage');
      const authData = authStorage ? JSON.parse(authStorage) : null;
      const token = authData?.state?.token;

      const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

      const response = await fetch(`${String(API_URL)}/api/v1/input/voice`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${String(token)}`,
        },
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Transcription failed');
      }

      const data = await response.json();
      const transcribedText = data.transcription || data.raw_content;

      // Add transcribed text to query
      setQuery((prev) => {
        const newText = prev + (prev ? ' ' : '') + transcribedText;
        return newText;
      });

      message.success('Voice transcribed successfully!');
      setShowRecordingModal(false);
      setRecordingTime(0);
    } catch (error: any) {
      message.error(error.message || 'Failed to transcribe audio');
    } finally {
      setIsTranscribing(false);
    }
  };

  const cancelRecording = () => {
    if (isRecording) {
      stopRecording();
    }
    setShowRecordingModal(false);
    setRecordingTime(0);
    recordingTimeRef.current = 0;
    setIsTranscribing(false);
  };

  const toggleRecording = () => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  };

  return (
    <>
      <div className="chat-input-container">
        <div className="input-wrapper">
          <div className="input-row">
            <TextArea
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyPress}
              placeholder={placeholder}
              autoSize={{ minRows: 2, maxRows: 6 }}
              disabled={isLoading}
              className="chat-input"
            />
            <div className="input-actions">
              <Button
                icon={isRecording ? <StopOutlined /> : <AudioOutlined />}
                onClick={toggleRecording}
                disabled={isLoading || isTranscribing}
                size="large"
                className={`voice-button ${isRecording ? 'recording' : ''}`}
                title={isRecording ? 'Stop recording' : 'Start voice input'}
                danger={isRecording}
              />
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={handleSubmit}
                loading={isLoading}
                disabled={!query.trim() || isLoading}
                size="large"
                className="send-button"
              >
                Send
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Recording Modal */}
      <Modal
        title="Voice Recording"
        open={showRecordingModal}
        onCancel={cancelRecording}
        footer={null}
        centered
        closable={!isTranscribing}
        maskClosable={false}
      >
        <Space direction="vertical" size="large" style={{ width: '100%', padding: '20px 0' }}>
          {/* Recording Timer */}
          <div style={{ textAlign: 'center' }}>
            <Text style={{ fontSize: '48px', fontFamily: 'monospace', fontWeight: 'bold' }}>
              {formatTime(recordingTime)}
            </Text>
            <div>
              <Text type="secondary">
                {isTranscribing ? 'Transcribing...' : isRecording ? 'Recording...' : 'Ready'}
              </Text>
            </div>
          </div>

          {/* Progress Bar */}
          {(isRecording || isTranscribing) && (
            <Progress
              percent={100}
              status="active"
              showInfo={false}
              strokeColor={isTranscribing ? '#1890ff' : '#52c41a'}
            />
          )}

          {/* Transcribing State */}
          {isTranscribing && (
            <div style={{ textAlign: 'center' }}>
              <Space direction="vertical">
                <Spin size="large" />
                <Text>Converting speech to text...</Text>
              </Space>
            </div>
          )}

          {/* Controls */}
          {!isTranscribing && (
            <div style={{ textAlign: 'center' }}>
              <Space size="middle">
                {isRecording && (
                  <Button
                    danger
                    size="large"
                    icon={<StopOutlined />}
                    onClick={stopRecording}
                  >
                    Stop Recording
                  </Button>
                )}
              </Space>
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
                <li>Speak clearly and at a steady pace</li>
                <li>Recording will auto-transcribe when you stop</li>
                <li>Use a quiet environment for best results</li>
              </ul>
            </Text>
          </div>
        </Space>
      </Modal>
    </>
  );
};
