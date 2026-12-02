// The views name a task's owner by role: the human by the display name the data file carries
// (humanName), the agents as Agents.
import { describe, expect, it } from 'vitest';
import { ownerLabel } from '../../src/utils/ownerDisplay';

describe('ownerDisplay', () => {
  it('labels the human by the configured name and the agents as Agents', () => {
    expect(ownerLabel('human', 'Alex')).toBe('Alex');
    expect(ownerLabel('human', 'Ada')).toBe('Ada');
    expect(ownerLabel('agents', 'Alex')).toBe('Agents');
  });
});
