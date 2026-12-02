import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import GanttHeader from '../../components/gantt/GanttHeader';
import { GanttDecorator } from './GanttDecorator';

const meta = {
  title: 'Gantt/GanttHeader',
  component: GanttHeader,
  decorators: [GanttDecorator()],
  parameters: { layout: 'padded' },
  tags: ['autodocs', 'confirmed'],
} satisfies Meta<typeof GanttHeader>;

export default meta;
type Story = StoryObj<typeof meta>;

/**
 * Asserts the header: top-row labels match their zoom's format, the second row starts with
 * the expected units, every top-row label starts where a second-row unit starts, and no
 * week-split bar is drawn.
 */
function header(primary: RegExp, firstUnits: string[]): Story['play'] {
  return async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const tops = canvas.getAllByTestId(/^gantt-date-label-primary-\d+$/);
    const units = canvas.getAllByTestId(/^gantt-date-label-\d+$/);
    await expect(tops.length).toBeGreaterThan(0);
    for (const top of tops) await expect(top.textContent).toMatch(primary);
    await expect(units.slice(0, firstUnits.length).map((u) => u.textContent)).toEqual(firstUnits);
    const unitLefts = units.map((u) => Math.round(u.getBoundingClientRect().left));
    for (const top of tops) {
      await expect(unitLefts).toContain(Math.round(top.getBoundingClientRect().left));
    }
    await expect(canvas.queryAllByTestId('gantt-week-split')).toEqual([]);
  };
}

/** Month view: primary shows month name, secondary shows week markers. */
export const MonthView: Story = {
  play: header(/^[A-Z][a-z]+ \d{4}$/, ['W1']),
};

/** Week view: primary shows week number, secondary shows day names. */
export const WeekView: Story = {
  decorators: [GanttDecorator({ zoomLevel: 'week' })],
  play: header(/^W\d+: [A-Z][a-z]{2} \d+ - [A-Z][a-z]{2} \d+$/, ['M', 'T', 'W', 'H', 'F', 'S', 'U']),
};

/** Day view: primary shows the full date; secondary shows each New York hour, 00 to 23. */
export const DayView: Story = {
  decorators: [GanttDecorator({ zoomLevel: 'day' })],
  play: header(/^(Sunday|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday), [A-Z][a-z]{2} \d+$/, Array.from({ length: 24 }, (_, h) => String(h).padStart(2, '0'))),
};

/** Year view: primary shows year, secondary shows quarter labels. */
export const YearView: Story = {
  decorators: [GanttDecorator({ zoomLevel: 'year' })],
  play: header(/^\d{4}$/, ['Q1', 'Q2', 'Q3', 'Q4']),
};

/** Quarter view: primary shows Q label with year, secondary shows month abbreviations. */
export const QuarterView: Story = {
  decorators: [GanttDecorator({ zoomLevel: 'quarter' })],
  play: header(/^Q[1-4] \d{4}$/, ['Oct', 'Nov', 'Dec']),
};
