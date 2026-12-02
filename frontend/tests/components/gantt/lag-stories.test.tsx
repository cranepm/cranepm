// R21: the lag stories show their lag box. Their predecessor was done, and done tasks are
// hidden by default (R10), so the arrow attached to the project row with no lag box.
import { render, screen, fireEvent } from '@testing-library/react';
import { composeStories } from '@storybook/react-vite';
import * as stories from '../../../src/stories/gantt/GanttChart.stories';

const { LagGap, LagAndSlackCoexist, CriticalPathWithLag, SlackToggleOff } = composeStories(stories);

describe('R21: the lag stories show the lag box between their two bars', () => {
  for (const [name, Story] of Object.entries({ LagGap, LagAndSlackCoexist, CriticalPathWithLag, SlackToggleOff })) {
    it(`${name} draws the +16h lag box from lag-1 to lag-2`, async () => {
      render(<Story />);
      // The decorator expands the project row on load; expand it here if it is collapsed.
      if (!screen.queryByTestId('gantt-taskbar-lag-1')) fireEvent.click(screen.getByTestId('gantt-chevron-lag'));
      expect(await screen.findByTestId('gantt-taskbar-lag-1')).toBeInTheDocument();
      expect(screen.getByTestId('lag-gap-lag-1->lag-2')).toBeInTheDocument();
      expect(screen.getAllByTestId('lag-label-lag-1->lag-2')[0]).toHaveTextContent('+16h');
    });
  }
});
