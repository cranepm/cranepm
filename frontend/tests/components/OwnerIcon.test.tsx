// Who does a task's work shows as an icon in every view: a person for the
// human, a bot for unattended agents, a bot with a speech bubble for attended agents; never a name or
// an initial. The class's role is the icon's accessible name, never the human's display name.
import { describe, expect, it } from 'vitest';
import { render } from '@testing-library/react';
import OwnerIcon from '../../src/components/OwnerIcon';

const icon = (owner: 'human' | 'agents' | null, attended = false) =>
  render(<OwnerIcon task={{ owner, attended }} />).container.querySelector('svg');

describe('OwnerIcon', () => {
  it('shows the person for the human, named by the role', () => {
    expect(icon('human')).toHaveClass('lucide-user');
    expect(icon('human')).toHaveAttribute('aria-label', 'Human');
    expect(icon('agents')).toHaveAttribute('aria-label', 'Unattended agents');
  });

  it('shows the bot for unattended agents and the bot with a speech bubble for attended agents', () => {
    expect(icon('agents')).toHaveClass('lucide-bot');
    expect(icon('agents')).not.toHaveClass('lucide-bot-message-square');
    expect(icon('agents', true)).toHaveClass('lucide-bot-message-square');
    expect(icon('agents', true)).toHaveAttribute('aria-label', 'Attended agents');
  });

  it('shows no letter, and nothing for a group, which occupies no role', () => {
    const { container } = render(<OwnerIcon task={{ owner: 'human', attended: false }} />);
    expect(container).toHaveTextContent('');
    expect(icon(null)).toBeNull();
  });
});
