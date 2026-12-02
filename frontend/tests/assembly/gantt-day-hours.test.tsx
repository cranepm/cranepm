// R20: the day-zoom hour ticks are New York hours, placed on the same
// x axis as the bars (R17), whatever the browser's zone. This file runs in Tokyo time.
// The suite has no Node types (tsconfig types: vitest/globals); declare the one global used.
declare const process: { env: Record<string, string | undefined> };
process.env.TZ = 'Asia/Tokyo';

import { render, screen, fireEvent } from '@testing-library/react';
import { DashboardProvider } from '../../src/context/DashboardContext';
import GanttChart from '../../src/components/GanttChart';
import minimal from '../../../contract/fixtures/minimal.json';
import type { DashboardData } from '../../src/context/DashboardContext';
import { zoomPxPerDay } from '../../src/utils/gantt-utils';

const PX_PER_DAY = zoomPxPerDay('day', 0, '2026-11-16'); // a day across the unmeasured chart area (jsdom lays out nothing)

function renderAtDayZoom() {
  render(
    <DashboardProvider data={minimal as DashboardData} initialZoomLevel="day">
      <GanttChart />
    </DashboardProvider>,
  );
  fireEvent.click(screen.getByTestId('gantt-chevron-0ga8bnxh'));
}

describe('R20: day-zoom hour ticks in New York time', () => {
  it('runs in a zone other than New York (the check could fail)', () => {
    expect(new Date('2026-11-16T14:00:00Z').getHours()).toBe(23);
  });

  it('places the 08 tick of 16 November one hour before qm4gpp99, which starts at 09:00 New York', () => {
    renderAtDayZoom();
    const fx9Left = parseFloat(screen.getByTestId('gantt-taskbar-qm4gpp99').style.left);
    const labels = screen.getAllByTestId(/^gantt-date-label-\d+$/);
    const eights = labels.filter(el => el.textContent === '08').map(el => parseFloat(el.style.left));
    const expected = fx9Left - PX_PER_DAY / 24;
    expect(eights.some(x => Math.abs(x - expected) < 1e-6)).toBe(true);
  });

  // t4sk0006: the reader reads each of the day's 24 hours.
  it('labels every tick with a New York hour, each hour of the day', () => {
    renderAtDayZoom();
    const texts = new Set(screen.getAllByTestId(/^gantt-date-label-\d+$/).map(el => el.textContent));
    expect([...texts].sort()).toEqual(Array.from({ length: 24 }, (_, h) => String(h).padStart(2, '0')));
  });
});
