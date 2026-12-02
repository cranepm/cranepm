import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, within } from 'storybook/test';
import FilterButton from '../components/sft/FilterButton';
import { bgPage, textPrimary } from '../tokens';

const meta = {
  title: 'SFT/FilterButton',
  component: FilterButton,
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
    filterBadgeCount: 10,
    filterPanelOpen: false,
    onToggle: fn(),
  },
} satisfies Meta<typeof FilterButton>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Play function: the badge (its count, or none at zero) and the chevron's direction. */
function button(badge: string | null, open: boolean): Story['play'] {
  return async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    if (badge === null) await expect(canvas.queryByTestId('filter-badge')).toBeNull();
    else await expect(canvas.getByTestId('filter-badge').textContent).toBe(badge);
    await expect(canvas.getByTestId('filter-chevron').style.transform).toBe(open ? 'rotate(180deg)' : 'none');
  };
}

/** Default: a count of 10 shows the badge "10"; the chevron points down. */
export const Default: Story = {
  play: button('10', false),
};

/** Badge visible: 7 active filters, the badge shows "7". */
export const WithBadge: Story = {
  args: {
    filterBadgeCount: 7,
  },
  play: button('7', false),
};

/** Badge at zero: no badge is shown. */
export const BadgeZero: Story = {
  args: {
    filterBadgeCount: 0,
  },
  play: button(null, false),
};

/** Panel open: the chevron rotated 180deg. */
export const PanelOpen: Story = {
  args: {
    filterPanelOpen: true,
  },
  play: button('10', true),
};

/** Panel open with badge: both the badge and the rotated chevron. */
export const PanelOpenWithBadge: Story = {
  args: {
    filterBadgeCount: 5,
    filterPanelOpen: true,
  },
  play: button('5', true),
};
