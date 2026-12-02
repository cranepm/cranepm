import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import ErrorBoundary from '../components/ErrorBoundary';
import { bgPage, textPrimary } from '../tokens';

/**
 * A component that always throws on render, used to demonstrate
 * ErrorBoundary's fallback UI.
 */
function ThrowingComponent(): never {
  throw new Error('Spectrograph sensor returned NaN — check ADC calibration');
}

/**
 * A normal child component that renders without error.
 */
function HealthyComponent() {
  return (
    <div style={{ padding: '24px', color: textPrimary }}>
      <h3 style={{ margin: '0 0 8px 0' }}>Dashboard Content</h3>
      <p style={{ margin: 0 }}>All systems operational. Observation pipeline running normally.</p>
    </div>
  );
}

const meta = {
  title: 'Components/ErrorBoundary',
  component: ErrorBoundary,
  parameters: { layout: 'centered' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  decorators: [
    (Story) => (
      <div style={{ backgroundColor: bgPage, padding: '24px', minWidth: '400px' }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof ErrorBoundary>;

export default meta;
type Story = StoryObj<typeof meta>;

export const NoError: Story = {
  args: {
    children: <HealthyComponent />,
  },
  play: async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    await expect(canvas.getByRole('heading', { name: 'Dashboard Content' })).toBeInTheDocument();
    await expect(canvas.queryByTestId('error-boundary-fallback')).toBeNull();
  },
};

export const WithError: Story = {
  args: {
    children: <ThrowingComponent />,
  },
  play: async ({ canvasElement }) => {
    const fallback = within(canvasElement).getByTestId('error-boundary-fallback');
    await expect(within(fallback).getByRole('heading', { name: 'Something went wrong' })).toBeInTheDocument();
    await expect(fallback).toHaveTextContent('Spectrograph sensor returned NaN — check ADC calibration');
    await expect(within(fallback).getByRole('button')).toBeInTheDocument();
  },
};
