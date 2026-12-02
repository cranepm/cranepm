import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import ProgressBar from '../components/ProgressBar';
import { done, inProgress } from '../tokens';
import { expectColour } from './play-helpers';

// One fill for percent complete: the in-progress colour below 100 %, the done colour at 100 %;
// no threshold colours.

const meta = {
  title: 'Components/ProgressBar',
  component: ProgressBar,
  parameters: { layout: 'centered' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  decorators: [
    (Story: React.ComponentType) => (
      <div style={{ width: '300px' }}>
        <Story />
      </div>
    ),
  ],
} as Meta;

export default meta;
type Story = StoryObj;

const HEIGHTS = { tiny: '4px', small: '12px', medium: '20px' } as const;

/** Play function: the fill's width and colour, the bar's height, and the label. */
function bar(percent: number, size: keyof typeof HEIGHTS, label = true): Story['play'] {
  return async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const colour = percent >= 100 ? done : inProgress;
    const fill = canvas.getByTestId('coverage-fill');
    await expect(fill.style.width).toBe(`${percent}%`);
    await expectColour(fill, 'background-color', colour);
    await expect(canvas.getByTestId('bar-container').style.height).toBe(HEIGHTS[size]);
    if (label) {
      const text = canvas.getByTestId('percentage-text');
      await expect(text).toHaveTextContent(`${percent}%`);
      await expectColour(text, 'color', colour);
    } else {
      await expect(canvas.queryByTestId('label-row')).toBeNull();
    }
  };
}

export const Default: Story = {
  render: () => <ProgressBar current={50} size="medium" />,
  play: bar(50, 'medium'),
};

export const Empty: Story = {
  render: () => <ProgressBar current={0} size="medium" />,
  play: bar(0, 'medium'),
};

export const Full: Story = {
  render: () => <ProgressBar current={100} size="medium" />,
  play: bar(100, 'medium'),
};

/** 99 % stays in the in-progress colour; only a complete bar turns green. */
export const AlmostFull: Story = {
  render: () => <ProgressBar current={99} size="medium" />,
  play: bar(99, 'medium'),
};

export const SmallValue: Story = {
  render: () => <ProgressBar current={5} size="medium" />,
  play: bar(5, 'medium'),
};

export const LargeValue: Story = {
  render: () => <ProgressBar current={95} size="medium" />,
  play: bar(95, 'medium'),
};

export const SmallSize: Story = {
  render: () => <ProgressBar current={50} size="small" />,
  play: bar(50, 'small'),
};

export const MediumSize: Story = {
  render: () => <ProgressBar current={50} size="medium" />,
  play: bar(50, 'medium'),
};

export const NoLabel: Story = {
  render: () => <ProgressBar current={65} size="medium" showLabel={false} />,
  play: bar(65, 'medium', false),
};

export const FillVariant: Story = {
  name: 'Fill without label',
  render: () => <ProgressBar current={45} size="medium" showLabel={false} />,
  play: bar(45, 'medium', false),
};

export const FillVariantTiny: Story = {
  name: 'Fill Tiny (TaskCard style)',
  render: () => <ProgressBar current={55} size="tiny" showLabel={false} />,
  play: bar(55, 'tiny', false),
};
