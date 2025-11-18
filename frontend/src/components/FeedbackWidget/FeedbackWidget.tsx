import { useState } from 'react';
import { Space, Button, Rate, Input, message, Popover } from 'antd';
import { LikeOutlined, DislikeOutlined, LikeFilled, DislikeFilled } from '@ant-design/icons';
import type { FeedbackRequest } from '../../types';
import './FeedbackWidget.css';

const { TextArea } = Input;

interface FeedbackWidgetProps {
  queryId: string;
  onFeedbackSubmit: (feedback: FeedbackRequest) => Promise<void>;
}

export const FeedbackWidget: React.FC<FeedbackWidgetProps> = ({
  queryId,
  onFeedbackSubmit,
}) => {
  const [helpful, setHelpful] = useState<boolean | null>(null);
  const [showDetails, setShowDetails] = useState(false);
  const [rating, setRating] = useState<number>(0);
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleHelpfulClick = async (isHelpful: boolean) => {
    setHelpful(isHelpful);

    if (!isHelpful) {
      // If not helpful, show detailed feedback form
      setShowDetails(true);
    } else {
      // If helpful, submit immediately
      try {
        setSubmitting(true);
        await onFeedbackSubmit({
          query_id: queryId,
          helpful: true,
          rating: 5,
        });
        message.success('Thank you for your feedback!');
      } catch (error) {
        message.error('Failed to submit feedback');
      } finally {
        setSubmitting(false);
      }
    }
  };

  const handleDetailedSubmit = async () => {
    try {
      setSubmitting(true);
      await onFeedbackSubmit({
        query_id: queryId,
        helpful: helpful!,
        rating: rating || undefined,
        comment: comment || undefined,
      });
      message.success('Thank you for your detailed feedback!');
      setShowDetails(false);
    } catch (error) {
      message.error('Failed to submit feedback');
    } finally {
      setSubmitting(false);
    }
  };

  const detailedFeedbackForm = (
    <div className="detailed-feedback-form">
      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
        <div>
          <div style={{ marginBottom: 8 }}>Rate this response:</div>
          <Rate value={rating} onChange={setRating} />
        </div>
        <div>
          <div style={{ marginBottom: 8 }}>Tell us more (optional):</div>
          <TextArea
            rows={3}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="What could be improved?"
            maxLength={500}
          />
        </div>
        <Button
          type="primary"
          onClick={handleDetailedSubmit}
          loading={submitting}
          block
        >
          Submit Feedback
        </Button>
      </Space>
    </div>
  );

  return (
    <div className="feedback-widget">
      <Space size="middle">
        <span className="feedback-label">Was this helpful?</span>
        <Popover
          content={showDetails ? detailedFeedbackForm : null}
          trigger="click"
          open={showDetails}
          onOpenChange={setShowDetails}
          placement="topLeft"
        >
          <Space>
            <Button
              type={helpful === true ? 'primary' : 'default'}
              icon={helpful === true ? <LikeFilled /> : <LikeOutlined />}
              onClick={() => handleHelpfulClick(true)}
              disabled={helpful !== null}
              loading={submitting && helpful === true}
            >
              Yes
            </Button>
            <Button
              type={helpful === false ? 'primary' : 'default'}
              danger={helpful === false}
              icon={helpful === false ? <DislikeFilled /> : <DislikeOutlined />}
              onClick={() => handleHelpfulClick(false)}
              disabled={helpful !== null}
            >
              No
            </Button>
          </Space>
        </Popover>
      </Space>
    </div>
  );
};
