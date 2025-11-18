import { Tabs, Card, Space, Typography, Empty } from 'antd';
import { TeamOutlined, ThunderboltOutlined } from '@ant-design/icons';
import type { Team } from '../../types';
import { useAppStore } from '../../store/useAppStore';
import './TeamTabs.css';

const { Title, Text } = Typography;

interface TeamTabsProps {
  teams: Team[];
  onQuickActionClick: (query: string) => void;
}

export const TeamTabs: React.FC<TeamTabsProps> = ({
  teams,
  onQuickActionClick,
}) => {
  const { selectedTeam, setSelectedTeam } = useAppStore();

  const handleTabChange = (key: string) => {
    setSelectedTeam(key === 'all' ? null : key);
  };

  const renderQuickActions = (team: Team) => {
    if (team.quick_actions.length === 0) {
      return <Empty description="No quick actions available" />;
    }

    return (
      <div className="quick-actions-grid">
        {team.quick_actions.map((action) => (
          <Card
            key={action.id}
            className="quick-action-card"
            hoverable
            onClick={() => onQuickActionClick(action.query)}
            size="small"
          >
            <Space direction="vertical" size="small">
              <div className="action-icon">{action.icon}</div>
              <Text strong className="action-label">
                {action.label}
              </Text>
              {action.description && (
                <Text type="secondary" className="action-description">
                  {action.description}
                </Text>
              )}
            </Space>
          </Card>
        ))}
      </div>
    );
  };

  const tabItems = [
    {
      key: 'all',
      label: (
        <span>
          <TeamOutlined /> All Teams
        </span>
      ),
      children: (
        <div className="all-teams-view">
          <Title level={4}>
            <ThunderboltOutlined /> Quick Actions from All Teams
          </Title>
          <Text type="secondary">
            Select a team tab above to see team-specific quick actions, or ask any question below.
          </Text>
        </div>
      ),
    },
    ...teams.map((team) => ({
      key: String(team.id),
      label: (
        <span>
          {team.icon || <TeamOutlined />} {team.name}
        </span>
      ),
      children: (
        <div className="team-tab-content">
          {team.description && (
            <Card size="small" className="team-description-card">
              <Text>{team.description}</Text>
            </Card>
          )}
          <Title level={5} className="quick-actions-title">
            <ThunderboltOutlined /> Quick Actions
          </Title>
          {renderQuickActions(team)}
        </div>
      ),
    })),
  ];

  return (
    <div className="team-tabs-container">
      <Tabs
        activeKey={selectedTeam || 'all'}
        onChange={handleTabChange}
        items={tabItems}
        type="card"
        className="team-tabs"
      />
    </div>
  );
};
