import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, within } from 'storybook/test';
import SFTZoomControls from '../components/sft/SFTZoomControls';
import { bgPage, textPrimary } from '../tokens';

const meta = {
  title: 'SFT/SFTZoomControls',
  component: SFTZoomControls,
  decorators: [
    (Story) => (
      <div style={{ padding: '16px', backgroundColor: bgPage, color: textPrimary, minHeight: '100vh' }}>
        <Story />
      </div>
    ),
  ],
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  args: {
    zoomLevel: 'Month',
    onZoomChange: fn(),
  },
} satisfies Meta<typeof SFTZoomControls>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Play function: the selected zoom and the five levels, coarsest first. */
function zoom(level: string): Story['play'] {
  return async ({ canvasElement }) => {
    const select = within(canvasElement).getByTestId<HTMLSelectElement>('zoom-dropdown');
    await expect(select.value).toBe(level);
    await expect(Array.from(select.options).map(o => o.value)).toEqual(['Year', 'Quarter', 'Month', 'Week', 'Day']);
  };
}

/** Default: Month selected. */
export const Default: Story = {
  play: zoom('Month'),
};

/** Year: the coarsest zoom level. */
export const YearZoom: Story = {
  args: {
    zoomLevel: 'Year',
  },
  play: zoom('Year'),
};

/** Quarter: the second coarsest zoom level. */
export const QuarterZoom: Story = {
  args: {
    zoomLevel: 'Quarter',
  },
  play: zoom('Quarter'),
};

/** Week: the second finest zoom level. */
export const WeekZoom: Story = {
  args: {
    zoomLevel: 'Week',
  },
  play: zoom('Week'),
};

/** Day: the finest zoom level. */
export const DayZoom: Story = {
  args: {
    zoomLevel: 'Day',
  },
  play: zoom('Day'),
};

