import {
  Terminal, BarChart3, FileText, Presentation, Users, Scale,
  CheckSquare, MonitorPlay, CodeXml, Layers, ChartLine,
  LetterText, Handshake, Plane, ClipboardCheck, PartyPopper,
  Pen, ClipboardPen, CircleQuestionMark, FileQuestionMark,
} from 'lucide-react';
import { taskTypeIcon, projectCategoryIcon } from '../typeConfig';
import { textMuted } from '../tokens';

export interface TypeIconProps {
  domain: 'task' | 'project';
  /** A task's type or a project's category; null for a group, which carries no type. */
  type: string | null;
  size?: number;
  color?: string;
  strokeWidth?: number;
}

const ICON_COMPONENTS: Record<string, React.ComponentType<any>> = {
  Terminal, BarChart3, FileText, Presentation, Users, Scale,
  CheckSquare, MonitorPlay, CodeXml, Layers, ChartLine,
  LetterText, Handshake, Plane, ClipboardCheck, PartyPopper,
  Pen, ClipboardPen, CircleQuestionMark, FileQuestionMark,
};

export default function TypeIcon({
  domain,
  type,
  size = 14,
  color = textMuted,
  strokeWidth = 2,
}: TypeIconProps) {
  // A value with no icon of its own gets the neutral icon of its vocabulary.
  const iconName = domain === 'task' ? taskTypeIcon(type) : projectCategoryIcon(type ?? '');
  const IconComp = ICON_COMPONENTS[iconName] ?? (domain === 'task' ? CircleQuestionMark : FileQuestionMark);

  return <IconComp size={size} color={color} strokeWidth={strokeWidth} />;
}
