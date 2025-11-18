import React, { useState, useRef, useEffect } from 'react';
import { Button, Card, Space, Typography, Progress, message, Spin } from 'antd';
import {
  AudioOutlined,
  PauseCircleOutlined,
  PlayCircleOutlined,
  StopOutlined,
  DeleteOutlined,
  SendOutlined,
} from '@ant-design/icons';

const { Text, Title } = Typography;

interface VoiceRecorderProps {
  onTranscriptionComplete: (data: {
    text: string;
    inputSourceId: number;
    metadata?: any;
  }) => void;
  onCancel?: () => void;
}

const VoiceRecorder: React.FC<VoiceRecorderProps> = ({
  onTranscriptionComplete,
  onCancel,
}) => {
  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [audioURL, setAudioURL] = useState<string | null>(null);
  const [transcriptionResult, setTranscriptionResult] = useState<{
    text: string;
    language?: string;
    duration?: number;
    wordCount?: number;
  } | null>(null);
  const [inputSourceId, setInputSourceId] = useState<number | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    // Cleanup on unmount
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
      if (audioURL) {
        URL.revokeObjectURL(audioURL);
      }
    };
  }, [audioURL]);

  const startRecording = async () => {
    try {
      // Reset transcription result when starting new recording
      setTranscriptionResult(null);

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
        const audioBlob = new Blob(audioChunksRef.current, { type: actualMimeType });
        setAudioBlob(audioBlob);
        setAudioURL(URL.createObjectURL(audioBlob));

        // Stop all tracks
        stream.getTracks().forEach((track) => track.stop());
      };

      mediaRecorder.start();
      setIsRecording(true);
      setIsPaused(false);

      // Start timer
      timerRef.current = setInterval(() => {
        setRecordingTime((prev) => prev + 1);
      }, 1000);
    } catch (error) {
      message.error('Failed to access microphone. Please check permissions.');
      console.error('Error accessing microphone:', error);
    }
  };

  const pauseRecording = () => {
    if (mediaRecorderRef.current && isRecording && !isPaused) {
      mediaRecorderRef.current.pause();
      setIsPaused(true);
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    }
  };

  const resumeRecording = () => {
    if (mediaRecorderRef.current && isRecording && isPaused) {
      mediaRecorderRef.current.resume();
      setIsPaused(false);

      // Resume timer
      timerRef.current = setInterval(() => {
        setRecordingTime((prev) => prev + 1);
      }, 1000);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      setIsPaused(false);

      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    }
  };

  const deleteRecording = () => {
    setAudioBlob(null);
    setRecordingTime(0);
    if (audioURL) {
      URL.revokeObjectURL(audioURL);
      setAudioURL(null);
    }
  };

  const submitRecording = async () => {
    if (!audioBlob) {
      message.error('No recording to submit');
      return;
    }

    setIsTranscribing(true);

    try {
      const formData = new FormData();
      formData.append('audio_file', audioBlob, 'recording.webm');

      const authStorage = localStorage.getItem('auth-storage');
      const authData = authStorage ? JSON.parse(authStorage) : null;
      const token = authData?.state?.token;

      const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

      const response = await fetch(`${API_URL}/api/v1/input/voice`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Transcription failed');
      }

      const data = await response.json();

      // Store transcription result to display (DON'T call callback yet)
      setTranscriptionResult({
        text: data.transcription || data.raw_content,
        language: data.language,
        duration: data.duration,
        wordCount: data.word_count,
      });

      // Store input source ID for later use
      setInputSourceId(data.input_source_id);

      message.success('Transcription complete! Review the result below.');
    } catch (error: any) {
      message.error(error.message || 'Failed to transcribe audio');
    } finally {
      setIsTranscribing(false);
    }
  };

  const handleContinueToGeneration = () => {
    if (!transcriptionResult || !inputSourceId) {
      message.error('No transcription available');
      return;
    }

    // NOW call the callback to advance the workflow
    onTranscriptionComplete({
      text: transcriptionResult.text,
      inputSourceId: inputSourceId,
      metadata: {
        duration: transcriptionResult.duration,
        wordCount: transcriptionResult.wordCount,
      },
    });
  };

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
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
          <Title level={4}>Voice Recording</Title>
          <Text type="secondary">
            Record your voice to create an SOP using AI transcription
          </Text>
        </div>

        {/* Recording Timer */}
        <div style={{ textAlign: 'center' }}>
          <Title level={2} style={{ margin: 0, fontFamily: 'monospace' }}>
            {formatTime(recordingTime)}
          </Title>
          {isRecording && (
            <Text type="secondary">
              {isPaused ? 'Paused' : 'Recording...'}
            </Text>
          )}
        </div>

        {/* Progress Bar */}
        {isRecording && (
          <Progress
            percent={100}
            status="active"
            showInfo={false}
            strokeColor={isPaused ? '#faad14' : '#52c41a'}
          />
        )}

        {/* Audio Player */}
        {audioURL && !isRecording && (
          <audio controls style={{ width: '100%' }}>
            <source src={audioURL} type="audio/webm" />
            Your browser does not support the audio element.
          </audio>
        )}

        {/* Recording Controls */}
        <div style={{ textAlign: 'center' }}>
          <Space size="middle">
            {!isRecording && !audioBlob && (
              <Button
                type="primary"
                size="large"
                icon={<AudioOutlined />}
                onClick={startRecording}
              >
                Start Recording
              </Button>
            )}

            {isRecording && !isPaused && (
              <>
                <Button
                  size="large"
                  icon={<PauseCircleOutlined />}
                  onClick={pauseRecording}
                >
                  Pause
                </Button>
                <Button
                  danger
                  size="large"
                  icon={<StopOutlined />}
                  onClick={stopRecording}
                >
                  Stop
                </Button>
              </>
            )}

            {isRecording && isPaused && (
              <>
                <Button
                  type="primary"
                  size="large"
                  icon={<PlayCircleOutlined />}
                  onClick={resumeRecording}
                >
                  Resume
                </Button>
                <Button
                  danger
                  size="large"
                  icon={<StopOutlined />}
                  onClick={stopRecording}
                >
                  Stop
                </Button>
              </>
            )}

            {audioBlob && !isRecording && !transcriptionResult && (
              <>
                <Button
                  size="large"
                  icon={<DeleteOutlined />}
                  onClick={deleteRecording}
                >
                  Delete
                </Button>
                <Button
                  type="primary"
                  size="large"
                  icon={<SendOutlined />}
                  onClick={submitRecording}
                  loading={isTranscribing}
                >
                  Transcribe
                </Button>
              </>
            )}
          </Space>
        </div>

        {/* Transcribing State */}
        {isTranscribing && (
          <div style={{ textAlign: 'center' }}>
            <Space direction="vertical">
              <Spin size="large" />
              <Text>Transcribing audio with AI...</Text>
            </Space>
          </div>
        )}

        {/* Transcription Result */}
        {transcriptionResult && !isTranscribing && (
          <>
            <Card
              style={{
                backgroundColor: '#f0f5ff',
                border: '1px solid #adc6ff',
              }}
            >
              <Space direction="vertical" style={{ width: '100%' }} size="small">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <Title level={5} style={{ margin: 0 }}>
                    Transcription Result
                  </Title>
                  <Space size="small">
                    {transcriptionResult.language && (
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        Language: {transcriptionResult.language}
                      </Text>
                    )}
                    {transcriptionResult.wordCount && (
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        Words: {transcriptionResult.wordCount}
                      </Text>
                    )}
                    {transcriptionResult.duration && (
                      <Text type="secondary" style={{ fontSize: '12px' }}>
                        Duration: {transcriptionResult.duration.toFixed(1)}s
                      </Text>
                    )}
                  </Space>
                </div>
                <Card
                  style={{
                    backgroundColor: 'white',
                    maxHeight: '200px',
                    overflowY: 'auto',
                  }}
                >
                  <Text style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
                    {transcriptionResult.text}
                  </Text>
                </Card>
              </Space>
            </Card>

            {/* Continue Button - Only show after transcription is complete */}
            <Button
              type="primary"
              size="large"
              block
              icon={<SendOutlined />}
              onClick={handleContinueToGeneration}
            >
              Continue to SOP Generation
            </Button>
          </>
        )}

        {/* Cancel Button - hide when transcription result is shown */}
        {onCancel && !isRecording && !isTranscribing && !transcriptionResult && (
          <Button block onClick={onCancel}>
            Cancel
          </Button>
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
              <li>Use a quiet environment for best results</li>
              <li>Maximum recording length: 25 MB (~2 hours)</li>
              <li>Supported formats: MP3, WAV, M4A, WebM</li>
            </ul>
          </Text>
        </div>
      </Space>
    </Card>
  );
};

export default VoiceRecorder;
