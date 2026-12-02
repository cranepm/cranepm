import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn, within } from 'storybook/test';
import SearchBar from '../../components/sft/SearchBar';
import { bgPage, border, inProgress, textPrimary } from '../../tokens';
import { computed, expectColour } from '../play-helpers';

const meta = {
  title: 'SFT/SearchBar',
  component: SearchBar,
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
    searchQuery: '',
    caseSensitive: false,
    onSearchChange: fn(),
    onCaseSensitiveChange: fn(),
  },
} satisfies Meta<typeof SearchBar>;

export default meta;
type Story = StoryObj<typeof meta>;

/** Play function: the query in the box, the clear button with it, and the match-case toggle. */
function search(query: string, caseSensitive: boolean): Story['play'] {
  return async ({ canvasElement }) => {
    const canvas = within(canvasElement);
    const input = canvas.getByTestId<HTMLInputElement>('search-input');
    await expect(input.value).toBe(query);
    await expect(computed(input, 'min-width')).toBe('200px');
    if (query === '') await expect(canvas.queryByTestId('search-clear-btn')).toBeNull();
    else await expect(canvas.getByTestId('search-clear-btn')).toBeInTheDocument();
    const toggle = canvas.getByTestId('match-case-toggle');
    await expect(toggle).toHaveAttribute('data-active', String(caseSensitive));
    await expectColour(toggle, 'border-top-color', caseSensitive ? inProgress : border);
  };
}

/** Default: empty query, case-insensitive, the clear button hidden. */
export const Default: Story = {
  play: search('', false),
};

/** With query: a non-empty searchQuery shows the clear button. */
export const WithQuery: Story = {
  args: {
    searchQuery: 'design review',
  },
  play: search('design review', false),
};

/** Case sensitive active: the toggle shows data-active=true with the --in-progress border. */
export const CaseSensitiveActive: Story = {
  args: {
    caseSensitive: true,
  },
  play: search('', true),
};

/** Query and case sensitive: the clear button and the active toggle show together. */
export const QueryAndCaseSensitive: Story = {
  args: {
    searchQuery: 'Design',
    caseSensitive: true,
  },
  play: search('Design', true),
};

/** Long query: the input keeps its min-width and does not collapse. */
export const LongQuery: Story = {
  args: {
    searchQuery: 'critical path dependency resolution',
  },
  play: search('critical path dependency resolution', false),
};
