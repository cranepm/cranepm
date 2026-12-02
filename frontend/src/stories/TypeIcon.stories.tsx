import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect } from 'storybook/test';
import TypeIcon from '../components/TypeIcon';
import { TASK_TYPE_ICON, PROJECT_TYPE_ICON, TASK_TYPE_LABELS, PROJECT_TYPE_LABELS } from '../typeConfig';
import { inProgress, done, notStarted, cancelled, bgCard, textMuted, textPrimary } from '../tokens';

const meta = {
  title: 'Components/TypeIcon',
  component: TypeIcon,
  parameters: { layout: 'centered' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  decorators: [
    (Story) => (
      <div style={{ background: bgCard, padding: '24px', color: textPrimary }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof TypeIcon>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the icon each value shows, entered by hand as the
// lucide class the reviewed icon renders with, independently of typeConfig ---

const TASK_ICON_CLASS: Record<string, string> = {
  code: 'terminal', papers: 'pen', analysis: 'chart-column', documentation: 'file-text',
  conference: 'presentation', meeting: 'users', committee: 'scale', review: 'square-check-big',
  paperwork: 'clipboard-pen', training: 'monitor-play',
};
const PROJECT_ICON_CLASS: Record<string, string> = {
  software: 'code-xml', infrastructure: 'layers', research: 'chart-line', proposal: 'text-initial',
  service: 'handshake', travel: 'plane', admin: 'clipboard-check', play: 'party-popper',
};

function icons(canvasElement: HTMLElement): SVGElement[] {
  return Array.from(canvasElement.querySelectorAll('svg.lucide'));
}

async function expectIcons(canvasElement: HTMLElement, classes: string[], stroke?: string): Promise<void> {
  const svgs = icons(canvasElement);
  await expect(svgs.map(svg => Array.from(svg.classList).find(c => c !== 'lucide'))).toEqual(classes.map(c => `lucide-${c}`));
  if (stroke !== undefined) for (const svg of svgs) await expect(svg.getAttribute('stroke')).toBe(stroke);
}

// Grid layout helper for multi-icon stories
const iconGrid = { display: 'flex', flexWrap: 'wrap' as const, gap: '16px' };
const iconCell = { display: 'flex', flexDirection: 'column' as const, alignItems: 'center' as const, gap: '4px', width: '80px' };
const labelStyle = { fontSize: '11px', color: textMuted, textAlign: 'center' as const };

// All 10 task type icons at default size, neutral gray
export const AllTaskTypes: Story = {
  args: { domain: 'task', type: 'code' },
  render: () => (
    <div style={iconGrid}>
      {Object.keys(TASK_TYPE_ICON).map((type) => (
        <div key={type} style={iconCell}>
          <TypeIcon domain="task" type={type} />
          <span style={labelStyle}>{TASK_TYPE_LABELS[type]}</span>
        </div>
      ))}
    </div>
  ),
  play: async ({ canvasElement }) => expectIcons(canvasElement, Object.keys(TASK_TYPE_ICON).map(t => TASK_ICON_CLASS[t]!), textMuted),
};

// All 7 project type icons at default size, neutral gray
export const AllProjectTypes: Story = {
  args: { domain: 'project', type: 'software' },
  render: () => (
    <div style={iconGrid}>
      {Object.keys(PROJECT_TYPE_ICON).map((type) => (
        <div key={type} style={iconCell}>
          <TypeIcon domain="project" type={type} />
          <span style={labelStyle}>{PROJECT_TYPE_LABELS[type]}</span>
        </div>
      ))}
    </div>
  ),
  play: async ({ canvasElement }) => expectIcons(canvasElement, Object.keys(PROJECT_TYPE_ICON).map(t => PROJECT_ICON_CLASS[t]!), textMuted),
};

// 10 task icons x the 4 task status colours
const statusColors = [
  { name: 'In Progress', color: inProgress },
  { name: 'Not Started', color: notStarted },
  { name: 'Done', color: done },
  { name: 'Canceled', color: cancelled },
];

export const StatusColored: Story = {
  args: { domain: 'task', type: 'code' },
  render: () => (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {statusColors.map(({ name, color }) => (
        <div key={name}>
          <div style={{ fontSize: '12px', color: textMuted, marginBottom: '8px' }}>{name}</div>
          <div style={iconGrid}>
            {Object.keys(TASK_TYPE_ICON).map((type) => (
              <div key={type} style={iconCell}>
                <TypeIcon domain="task" type={type} color={color} />
                <span style={labelStyle}>{TASK_TYPE_LABELS[type]}</span>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  ),
  play: async ({ canvasElement }) => {
    const types = Object.keys(TASK_TYPE_ICON);
    await expectIcons(canvasElement, statusColors.flatMap(() => types.map(t => TASK_ICON_CLASS[t]!)));
    const svgs = icons(canvasElement);
    for (const [g, { color }] of statusColors.entries()) {
      for (let i = 0; i < types.length; i++) await expect(svgs[g * types.length + i]!.getAttribute('stroke')).toBe(color);
    }
  },
};

// Terminal icon at 12px, 13px, 14px, 18px
export const SizeVariants: Story = {
  args: { domain: 'task', type: 'code' },
  render: () => (
    <div style={{ display: 'flex', gap: '24px', alignItems: 'flex-end' }}>
      {[12, 13, 14, 18].map((size) => (
        <div key={size} style={iconCell}>
          <TypeIcon domain="task" type="code" size={size} />
          <span style={labelStyle}>{size}px</span>
        </div>
      ))}
    </div>
  ),
  play: async ({ canvasElement }) => {
    await expectIcons(canvasElement, ['terminal', 'terminal', 'terminal', 'terminal']);
    await expect(icons(canvasElement).map(svg => svg.getAttribute('width'))).toEqual(['12', '13', '14', '18']);
  },
};

// A type or category the frontend has no icon for gets its vocabulary's neutral icon:
// CircleQuestionMark for a task type, FileQuestionMark for a category, beside a known one.
export const UnknownType: Story = {
  args: { domain: 'task', type: 'teaching' },
  render: () => (
    <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
      <div style={iconCell}>
        <TypeIcon domain="task" type="code" />
        <span style={labelStyle}>code (known)</span>
      </div>
      <div style={iconCell}>
        <TypeIcon domain="task" type="teaching" />
        <span style={labelStyle}>teaching (unknown task type)</span>
      </div>
      <div style={iconCell}>
        <TypeIcon domain="project" type="dojo" />
        <span style={labelStyle}>dojo (unknown category)</span>
      </div>
    </div>
  ),
  play: async ({ canvasElement }) => expectIcons(canvasElement, ['terminal', 'circle-question-mark', 'file-question-mark'], textMuted),
};
