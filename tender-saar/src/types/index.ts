export interface MatchCardProps {
  department: string;
  title: string;
  amount: string;
  match: number;
  location: string;
}

export interface NotificationCardProps {
  title: string;
  subtitle: string;
}

export interface DashboardStat {
  label: string;
  value: string;
  growth: string;
}