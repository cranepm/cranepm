import React from 'react';
import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, userEvent, within } from 'storybook/test';
import DatePicker from '../components/sft/DatePicker';
import { bgPage, inProgress, slack, textPrimary } from '../tokens';
import { computed, expectColour } from './play-helpers';

const meta = {
  title: 'SFT/DatePicker',
  component: DatePicker,
  decorators: [
    (Story) => (
      <div style={{ padding: '16px', backgroundColor: bgPage, color: textPrimary, minHeight: '400px' }}>
        <Story />
      </div>
    ),
  ],
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  args: {
    currentDate: '2026-03-15',
    onDateChange: fn(),
    // "Today" is the data file's data date in New York, never the clock.
    today: '2026-03-16',
  },
} satisfies Meta<typeof DatePicker>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: the date shown, the month step at the default zoom, and
// the open calendar's selection and "today" ring ---

/** The date shown, the calendar closed, and the date one arrow click away (month steps). */
function nav(shown: string, arrow: 'prev' | 'next', expected: string): Story['play'] {
  return async ({ canvasElement, args }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByTestId('time-display').textContent).toBe(shown);
    await expect(canvas.queryByTestId('calendar-popover')).toBeNull();
    await expect(canvas.getByTestId('time-nav-prev')).toHaveAttribute('aria-label', 'Previous month');
    await expect(canvas.getByTestId('time-nav-next')).toHaveAttribute('aria-label', 'Next month');
    await userEvent.click(canvas.getByTestId(`time-nav-${arrow}`));
    await expect(args.onDateChange).toHaveBeenCalledWith(expected);
  };
}

/** The open calendar: its month, the selected day, the data date's ring, the Today button. */
async function expectCalendar(canvasElement: HTMLElement, selected: number, ringed: number | null, todayEnabled: boolean): Promise<void> {
  const canvas = within(canvasElement);
  const popover = await canvas.findByTestId('calendar-popover');
  await expect(popover).toHaveTextContent('March 2026');
  await expectColour(canvas.getByTestId(`cal-day-${selected}`), 'background-color', inProgress);
  if (ringed !== null) {
    const day = canvas.getByTestId(`cal-day-${ringed}`);
    await expectColour(day, 'outline-color', slack);
    await expect(computed(day, 'outline-width')).toBe('2px');
  } else {
    await expect(computed(canvas.getByTestId(`cal-day-${selected}`), 'outline-style')).toBe('none');
  }
  await expect(computed(canvas.getByTestId('datepicker-today-button'), 'opacity')).toBe(todayEnabled ? '1' : '0.4');
}

function StatefulDatePicker() {
  const [date, setDate] = React.useState('2026-03-15');
  return (
    <DatePicker
      currentDate={date}
      onDateChange={setDate}
      today="2026-03-16"
    />
  );
}


/** Default: the current date, 2026-03-15, in the button group; the arrows step a month. */
export const Default: Story = {
  play: nav('2026-03-15', 'prev', '2026-02-15'),
};

/** January edge: prev wraps to Dec 2025. */
export const JanuaryEdge: Story = {
  args: {
    currentDate: '2026-01-15',
  },
  play: nav('2026-01-15', 'prev', '2025-12-15'),
};

/** December edge: next wraps to Jan 2027. */
export const DecemberEdge: Story = {
  args: {
    currentDate: '2026-12-15',
  },
  play: nav('2026-12-15', 'next', '2027-01-15'),
};

/** End of month: from Mar 31, prev clamps to Feb 28. */
export const EndOfMonth: Story = {
  args: {
    currentDate: '2026-03-31',
  },
  play: nav('2026-03-31', 'prev', '2026-02-28'),
};

/** Calendar open: click any day to select it and the display follows. The Today button is enabled (date ≠ today). */
export const CalendarOpen: Story = {
  render: () => <StatefulDatePicker />,
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const displayBtn = canvas.getByTestId('time-display');
    await userEvent.click(displayBtn);
    await expectCalendar(canvasElement, 15, 16, true);
  },
};

/** Today selected: the current date is the data date's day, so the Today ring and the selection coincide. */
export const TodaySelected: Story = {
  render: () => <DatePicker currentDate="2026-03-16" onDateChange={fn()} today="2026-03-16" />,
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const displayBtn = canvas.getByTestId('time-display');
    await userEvent.click(displayBtn);
    await expectCalendar(canvasElement, 16, null, false);
  },
};
