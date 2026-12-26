import {
  Bell,
  Briefcase,
  Building2,
  CalendarCheck,
  CircleHelp,
  ClipboardList,
  Database,
  FileText,
  LineChart,
  MessageSquareReply,
  Settings,
  Timer,
  Type,
  Users,
} from 'lucide-react';

export const NAV = [
  {
    label: 'Every day',
    items: [
      { to: '/', label: 'Today', icon: CalendarCheck },
      { to: '/follow-ups', label: 'Follow-ups', icon: Timer },
      { to: '/replies', label: 'Replies', icon: MessageSquareReply },
      { to: '/reminders', label: 'Reminders', icon: Bell },
    ],
  },
  {
    label: 'People',
    items: [
      { to: '/people', label: 'People', icon: Users },
      { to: '/companies', label: 'Companies', icon: Building2 },
      { to: '/messages', label: 'Messages', icon: Type },
    ],
  },
  {
    label: 'Jobs',
    items: [
      { to: '/jobs', label: 'Jobs', icon: Briefcase },
      { to: '/applications', label: 'Applications', icon: ClipboardList },
      { to: '/documents', label: 'Documents', icon: FileText },
    ],
  },
  {
    label: 'You',
    items: [
      { to: '/progress', label: 'Progress', icon: LineChart },
      { to: '/data', label: 'Import and data', icon: Database },
      { to: '/settings', label: 'Settings', icon: Settings },
      { to: '/help', label: 'Help', icon: CircleHelp },
    ],
  },
];

export const PAGES = NAV.flatMap((group) => group.items);
