import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, within } from 'storybook/test';
import Legend from '../../components/gantt/Legend';
import { bgHover, bgPage, bgSelected, criticalPath, danger, done, inProgress, notStarted, selection, textSecondary, warning } from '../../tokens';
import { expectColour } from '../play-helpers';

const meta = {
  title: 'Gantt/Legend',
  component: Legend,
  parameters: { layout: 'padded' },
  // A story tagged `confirmed` runs in the test suite, and its play function asserts its state.
  tags: ['autodocs', 'confirmed'],
  args: {
    onToggle: fn(),
  },
  decorators: [
    (Story) => (
      <div style={{ backgroundColor: bgPage, padding: 16 }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof Legend>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Legend visible: three statuses, critical and selection, arrows, slack, lag, the three overrun bands, today and milestone. */
export const Visible: Story = {
  args: { visible: true },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expectColour(canvas.getByTestId('legend-toggle'), 'background-color', bgSelected);
    await expectColour(canvas.getByTestId('legend-swatch-done'), 'background-color', done);
    await expectColour(canvas.getByTestId('legend-swatch-in-progress'), 'background-color', inProgress);
    await expectColour(canvas.getByTestId('legend-swatch-not-started'), 'background-color', notStarted);
    await expectColour(canvas.getByTestId('legend-swatch-critical'), 'border-top-color', criticalPath);
    await expectColour(canvas.getByTestId('legend-swatch-selected'), 'border-top-color', selection);
    await expectColour(canvas.getByTestId('legend-swatch-overrun-hard'), 'border-top-color', danger);
    await expectColour(canvas.getByTestId('legend-swatch-overrun-soft'), 'border-top-color', warning);
    await expectColour(canvas.getByTestId('legend-swatch-overrun-unbound'), 'border-top-color', textSecondary);
    await expect(canvas.getByText('Overrun (deadline not shown)')).toBeInTheDocument();
    await expect(canvas.getByTestId('legend-item-today')).toHaveTextContent('Today');
    await expect(canvas.getByTestId('legend-item-milestone')).toHaveTextContent('Milestone');
    // Cancelled tasks are not in the Gantt: no cancelled entry.
    await expect(canvas.queryByText(/cancel/i)).toBeNull();
  },
};

/** Legend hidden: only the toggle button, in its unselected state. */
export const Hidden: Story = {
  args: { visible: false },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expectColour(canvas.getByTestId('legend-toggle'), 'background-color', bgHover);
    await expect(canvas.queryByTestId('legend-row-1')).toBeNull();
  },
};
