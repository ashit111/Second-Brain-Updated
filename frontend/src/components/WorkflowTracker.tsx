import React from 'react';
import { Steps, Card, Progress, Alert, Space, Typography } from 'antd';
import {
  CheckCircleOutlined,
  LoadingOutlined,
  ClockCircleOutlined,
  WarningOutlined,
} from '@ant-design/icons';

const { Text } = Typography;

interface WorkflowStep {
  title: string;
  description?: string;
  status: 'wait' | 'process' | 'finish' | 'error';
  progress?: number;
  error?: string;
  metadata?: Record<string, any>;
}

interface WorkflowTrackerProps {
  steps: WorkflowStep[];
  currentStep: number;
  title?: string;
  showProgress?: boolean;
}

export const WorkflowTracker: React.FC<WorkflowTrackerProps> = ({
  steps,
  currentStep,
  title,
  showProgress = true,
}) => {
  const getStepIcon = (status: WorkflowStep['status']) => {
    switch (status) {
      case 'finish':
        return <CheckCircleOutlined />;
      case 'process':
        return <LoadingOutlined />;
      case 'error':
        return <WarningOutlined />;
      default:
        return <ClockCircleOutlined />;
    }
  };

  // Calculate progress based on completed steps only
  const completedSteps = steps.filter(s => s.status === 'finish').length;
  const overallProgress = Math.round((completedSteps / steps.length) * 100);
  const hasError = steps.some((step) => step.status === 'error');

  return (
    <Card title={title || 'Workflow Progress'} style={{ marginBottom: 24 }}>
      <Space direction="vertical" size="large" style={{ width: '100%' }}>
        {/* Overall Progress Bar */}
        {showProgress && (
          <div>
            <Text strong>Overall Progress: {overallProgress}%</Text>
            <Progress
              percent={overallProgress}
              status={hasError ? 'exception' : currentStep >= steps.length - 1 ? 'success' : 'active'}
              strokeColor={{
                from: '#108ee9',
                to: '#87d068',
              }}
            />
          </div>
        )}

        {/* Steps */}
        <Steps
          current={currentStep}
          status={hasError ? 'error' : undefined}
          items={steps.map((step, index) => ({
            title: step.title,
            description: step.description,
            status: step.status,
            icon: getStepIcon(step.status),
            subTitle: step.progress !== undefined ? `${step.progress}%` : undefined,
          }))}
        />

        {/* Error Alert */}
        {hasError && (
          <Alert
            message="Workflow Error"
            description={
              typeof steps.find((s) => s.status === 'error')?.error === 'string'
                ? steps.find((s) => s.status === 'error')?.error
                : JSON.stringify(steps.find((s) => s.status === 'error')?.error) || 'An error occurred during the workflow'
            }
            type="error"
            showIcon
          />
        )}

        {/* Current Step Details */}
        {steps[currentStep] && steps[currentStep].metadata && (
          <Card size="small" type="inner" title={`${steps[currentStep].title} - Details`}>
            <Space direction="vertical" size="small">
              {Object.entries(steps[currentStep].metadata!).map(([key, value]) => (
                <Text key={key}>
                  <Text strong>{key}:</Text> {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                </Text>
              ))}
            </Space>
          </Card>
        )}
      </Space>
    </Card>
  );
};

// Explicit type re-export for module resolution
export type { WorkflowStep };
