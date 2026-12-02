import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import KeyboardLegend from '../components/KeyboardLegend';
import { bgPage } from '../tokens';

const meta = {
  title: 'Components/KeyboardLegend',
  component: KeyboardLegend,
  parameters: { layout: 'fullscreen' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  decorators: [
    (Story) => (
      <div style={{ backgroundColor: bgPage, minHeight: '100vh' }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof KeyboardLegend>;

export default meta;
type Story = StoryObj<typeof meta>;

/** The legend on the Gantt tab: the keys the Gantt handles (keyboardShortcuts.ts). */
export const Open: Story = {
  args: {
    open: true,
    onClose: () => {},
    tab: 'gantt',
  },
  play: async ({ canvasElement }) => {
    const grid = within(within(canvasElement).getByTestId('keyboard-legend-grid'));
    for (const text of ['Previous / next task', 'First / last task', 'Toggle selection', 'Clear selection', 'Zoom in / out', 'Collapse / expand the selected summary task']) {
      await expect(grid.getByText(text)).toBeInTheDocument();
    }
    await expect(grid.queryByText('Select the focused task')).toBeNull();
  },
};

/** On the Tasks tab: navigation, Enter, Esc and expand; no zoom, no Space. */
export const TasksTab: Story = {
  args: {
    open: true,
    onClose: () => {},
    tab: 'tasks',
  },
  play: async ({ canvasElement }) => {
    const grid = within(within(canvasElement).getByTestId('keyboard-legend-grid'));
    for (const text of ['Previous / next task', 'First / last task', 'Select the focused task', 'Clear selection', 'Collapse / expand a summary task']) {
      await expect(grid.getByText(text)).toBeInTheDocument();
    }
    await expect(grid.queryByText('Zoom in / out')).toBeNull();
    await expect(grid.queryByText('Toggle selection')).toBeNull();
  },
};

/** On the Projects tab: only Esc, which closes the legend. */
export const ProjectsTab: Story = {
  args: {
    open: true,
    onClose: () => {},
    tab: 'projects',
  },
  play: async ({ canvasElement }) => {
    const grid = within(within(canvasElement).getByTestId('keyboard-legend-grid'));
    await expect(grid.getByText('Close this panel')).toBeInTheDocument();
    await expect(grid.queryByText('Previous / next task')).toBeNull();
    await expect(grid.queryByText('Zoom in / out')).toBeNull();
  },
};

/** Closed: nothing renders. */
export const Closed: Story = {
  args: {
    open: false,
    onClose: () => {},
  },
  play: async ({ canvasElement }) => {
    await expect(within(canvasElement).queryByTestId('keyboard-legend')).toBeNull();
  },
};
