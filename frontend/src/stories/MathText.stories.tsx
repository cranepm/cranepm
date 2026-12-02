import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, within } from 'storybook/test';
import { MathText } from '../components/MathText';

const meta = {
  title: 'Components/MathText',
  component: MathText,
  parameters: { layout: 'centered' },
  // `confirmed` runs these stories in the test suite; each play function asserts its story's state.
  tags: ['autodocs', 'confirmed'],
  decorators: [
    (Story) => (
      <div style={{ color: '#e6e6e6', fontSize: '16px' }}>
        <Story />
      </div>
    ),
  ],
} satisfies Meta<typeof MathText>;

export default meta;
type Story = StoryObj<typeof meta>;

// --- Play-function checks: each $…$ segment is typeset by KaTeX (its TeX source kept
// in the MathML annotation, a typeset construct present), and plain text stays plain ---

interface MathState {
  tex?: string[];
  construct?: string;
  text?: string[];
  plain?: string;
  empty?: boolean;
}

function math(state: MathState): Story['play'] {
  return async ({ canvasElement }) => {
    const root = within(canvasElement).getByTestId('mathtext');
    const annotations = Array.from(root.querySelectorAll('annotation')).map(a => a.textContent);
    await expect(annotations).toEqual(state.tex ?? []);
    await expect(root.querySelectorAll('.katex').length).toBe((state.tex ?? []).length);
    if (state.construct !== undefined) await expect(root.querySelector(state.construct)).not.toBeNull();
    if (state.text !== undefined) {
      const texts = Array.from(root.children).filter(c => c.querySelector('.katex') === null).map(c => c.textContent);
      await expect(texts).toEqual(state.text);
    }
    if (state.plain !== undefined) {
      await expect(root.children.length).toBe(0);
      await expect(root.textContent).toBe(state.plain);
    }
    if (state.empty) {
      await expect(root.textContent).toBe('');
      await expect(root.children.length).toBe(0);
    }
  };
}

export const SimpleEquation: Story = {
  args: {
    children: '$E = mc^2$',
  },
  play: math({ tex: ['E = mc^2'], construct: '.msupsub' }),
};

export const Fraction: Story = {
  args: {
    children: '$\\frac{a}{b} + \\frac{c}{d}$',
  },
  play: math({ tex: ['\\frac{a}{b} + \\frac{c}{d}'], construct: '.mfrac' }),
};

export const Summation: Story = {
  args: {
    children: '$\\sum_{i=1}^{n} x_i$',
  },
  play: math({ tex: ['\\sum_{i=1}^{n} x_i'], construct: '.mop' }),
};

export const PlainText: Story = {
  args: {
    children: 'Calibrate solar wind sensor array',
  },
  play: math({ plain: 'Calibrate solar wind sensor array' }),
};

export const MixedContent: Story = {
  args: {
    children: 'Solve $\\int_0^1 f(x)\\,dx$ numerically',
  },
  play: math({ tex: ['\\int_0^1 f(x)\\,dx'], construct: '.mop', text: ['Solve ', ' numerically'] }),
};

export const GreekLetters: Story = {
  args: {
    children: '$\\alpha + \\beta = \\gamma$',
  },
  play: math({ tex: ['\\alpha + \\beta = \\gamma'] }),
};

export const EmptyInput: Story = {
  args: {
    children: '',
  },
  play: math({ empty: true }),
};

export const NullInput: Story = {
  args: {
    children: null,
  },
  play: math({ empty: true }),
};

export const SquareRoot: Story = {
  args: {
    children: '$\\sqrt{x^2 + y^2}$',
  },
  play: math({ tex: ['\\sqrt{x^2 + y^2}'], construct: '.sqrt' }),
};

export const Matrix: Story = {
  args: {
    children: '$\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}$',
  },
  play: math({ tex: ['\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}'], construct: '.mtable' }),
};
