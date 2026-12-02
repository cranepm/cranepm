// ProjectSelector.test.tsx
// Generated from sft-projectselector-test-specs.yaml
// Decision document: decisions-sharedfiltertoolbar.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ProjectSelector from '../../../src/components/sft/ProjectSelector';
import { resolveToken } from '../../test-utils/tokens';

describe('ProjectSelector', () => {

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- RENDERING: DISPLAY TEXT (4 tests) ---

  describe('rendering: display text', () => {

    // Decisions: [SFT-04, SFT-06] - Default "All Projects" when no selection
    it('Shows \'All\' when no projects are selected (default state)', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('project-selector')).toBeInTheDocument();
      expect(screen.getByText('All')).toBeInTheDocument();
    });

    // Decisions: [SFT-06] - Single selection shows project name
    it('Shows the project name when exactly one project is selected', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={['proj-a']}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('project-selector')).toBeInTheDocument();
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    });

    // Decisions: [SFT-06] - Multiple selection shows count
    it('Shows count \'N\' when two or more projects are selected', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
            { id: 'proj-c', name: 'Project Gamma' },
          ]}
          selectedProjectIds={['proj-a', 'proj-b']}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('project-selector')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument();
    });

    describe('edge cases', () => {

      // Decisions: [SFT-05, SFT-04] - Empty selection identical to default
      it('Empty project selection displays \'All\' identical to default', () => {
        render(
          <ProjectSelector
            projects={[
              { id: 'proj-a', name: 'Project Alpha' },
            ]}
            selectedProjectIds={[]}
            onProjectChange={vi.fn()}
          />
        );
        expect(screen.getByText('All')).toBeInTheDocument();
      });

    });

  });

  // --- INTERACTIONS: DROPDOWN AND SELECTION (6 tests) ---

  describe('interactions: dropdown and selection', () => {

    // Decisions: [SFT-101, SFT-113] - Click trigger opens dropdown
    it('Clicking the trigger button opens the dropdown menu', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.getByText('All')).toBeInTheDocument();
      expect(screen.getByTestId('project-dropdown-menu')).toBeInTheDocument();
    });

    // Decisions: [SFT-101, SFT-113] - Click trigger again closes dropdown
    it('Clicking the trigger again closes an already-open dropdown', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.getByText('All')).toBeInTheDocument();
      expect(screen.queryByTestId('project-dropdown-menu')).not.toBeInTheDocument();
    });

    // Decisions: [SFT-101, SFT-113] - Click item adds to selection
    it('Clicking an unselected project item adds it to the selection', async () => {
      const onProjectChange = vi.fn();
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={onProjectChange}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      await userEvent.click(screen.getByTestId('project-item-proj-a'));
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(onProjectChange).toHaveBeenCalledWith(['proj-a']);
    });

    // Decisions: [SFT-101, SFT-113] - Click selected item removes from selection
    it('Clicking an already-selected project item removes it from the selection', async () => {
      const onProjectChange = vi.fn();
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={['proj-a', 'proj-b']}
          onProjectChange={onProjectChange}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      await userEvent.click(screen.getByTestId('project-item-proj-a'));
      expect(screen.getByText('2')).toBeInTheDocument();
      expect(onProjectChange).toHaveBeenCalledWith(['proj-b']);
    });

    // Decisions: [SFT-101, SFT-113] - Dropdown lists all projects
    it('Dropdown menu lists all project items from the projects prop', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
            { id: 'proj-c', name: 'Project Gamma' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByText('Project Beta')).toBeInTheDocument();
      expect(screen.getByText('Project Gamma')).toBeInTheDocument();
      expect(document.querySelectorAll('[data-testid^="project-item-"]')).toHaveLength(3);
    });

    // Decisions: [SFT-101] - Selected item shows checkmark
    it('Selected project item shows a checkmark indicator', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={['proj-a']}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(
        document.querySelector('[data-testid="project-item-proj-a"] [data-testid="project-checkmark"]')
      ).toBeInTheDocument();
      expect(
        document.querySelector('[data-testid="project-item-proj-b"] [data-testid="project-checkmark"]')
      ).not.toBeInTheDocument();
    });

  });

  // --- BOUNDARY AND ERROR (5 tests) ---

  describe('boundary and error', () => {

    describe('edge cases', () => {

      // Decisions: [SFT-06, SFT-04] - Single project list still shows "All Projects"
      it('Renders correctly with only one project in the list', () => {
        render(
          <ProjectSelector
            projects={[
              { id: 'proj-a', name: 'Project Alpha' },
            ]}
            selectedProjectIds={[]}
            onProjectChange={vi.fn()}
          />
        );
        expect(screen.getByText('All')).toBeInTheDocument();
        expect(screen.getByTestId('project-dropdown-trigger')).toBeInTheDocument();
      });

      // Decisions: [SFT-04, SFT-06] - Empty projects array
      it('Renders \'All\' when projects array is empty', () => {
        render(
          <ProjectSelector
            projects={[]}
            selectedProjectIds={[]}
            onProjectChange={vi.fn()}
          />
        );
        expect(screen.getByText('All')).toBeInTheDocument();
        expect(screen.getByTestId('project-dropdown-trigger')).toBeInTheDocument();
      });

      // Decisions: [SFT-06, SFT-05] - All selected shows count text
      it('Selecting all projects is equivalent to no filter (shows count \'N\' text)', () => {
        render(
          <ProjectSelector
            projects={[
              { id: 'proj-a', name: 'Project Alpha' },
              { id: 'proj-b', name: 'Project Beta' },
            ]}
            selectedProjectIds={['proj-a', 'proj-b']}
            onProjectChange={vi.fn()}
          />
        );
        expect(screen.getByTestId('project-selector')).toBeInTheDocument();
        expect(screen.getByText('2')).toBeInTheDocument();
      });

      // Decisions: [SFT-06, SFT-113] - Mismatched IDs handled gracefully
      it('Handles selectedProjectIds containing IDs not in the projects array', () => {
        render(
          <ProjectSelector
            projects={[
              { id: 'proj-a', name: 'Project Alpha' },
            ]}
            selectedProjectIds={['proj-z']}
            onProjectChange={vi.fn()}
          />
        );
        expect(screen.getByTestId('project-selector')).toBeInTheDocument();
        expect(screen.getByTestId('project-dropdown-trigger')).toBeInTheDocument();
        expect(screen.getByText('1')).toBeInTheDocument();
      });

      // Decisions: [SFT-05, SFT-113] - Deselect last calls with empty array
      it('Deselecting the last selected project calls onChange with empty array', async () => {
        const onProjectChange = vi.fn();
        render(
          <ProjectSelector
            projects={[
              { id: 'proj-a', name: 'Project Alpha' },
              { id: 'proj-b', name: 'Project Beta' },
            ]}
            selectedProjectIds={['proj-a']}
            onProjectChange={onProjectChange}
          />
        );
        await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
        await userEvent.click(screen.getByTestId('project-item-proj-a'));
        expect(screen.getByText('Project Alpha')).toBeInTheDocument();
        expect(onProjectChange).toHaveBeenCalledWith([]);
      });

    });

  });

  // --- VISUAL: DESIGN TOKEN VERIFICATION (7 tests) ---

  describe('visual: design token verification', () => {

    // Decisions: [SFT-80] - Trigger background uses --bg-page
    it('Trigger button uses --bg-page background token', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByText('All')).toBeInTheDocument();
      expect(screen.getByTestId('project-dropdown-trigger')).toHaveStyle({
        backgroundColor: resolveToken('--bg-page'),
      });
    });

    // Decisions: [SFT-80] - Trigger border uses --border
    it('Trigger button uses --border token for default border', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByText('All')).toBeInTheDocument();
      expect(screen.getByTestId('project-dropdown-trigger')).toHaveStyle({
        borderColor: resolveToken('--border'),
      });
    });

    // Decisions: [SFT-80] - Trigger border radius 4px
    it('Trigger button has 4px border radius distinguishing it from pill toggles', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByText('All')).toBeInTheDocument();
      expect(screen.getByTestId('project-dropdown-trigger')).toHaveStyle({
        borderRadius: '4px',
      });
    });

    // Decisions: [SFT-07, SFT-101, BC-05] - Active filter uses bg-selected (BC-05 compliant)
    it('Trigger uses --bg-selected background and --text-primary color when project filter is active', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={['proj-a']}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByTestId('project-dropdown-trigger')).toHaveStyle({
        backgroundColor: resolveToken('--bg-selected'),
      });
      expect(screen.getByTestId('project-dropdown-trigger')).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });

    // Decisions: [SFT-07, SFT-80] - No highlight when no filter
    it('Trigger border uses default --border token when no project filter active', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByText('All')).toBeInTheDocument();
      expect(screen.getByTestId('project-dropdown-trigger')).toHaveStyle({
        borderColor: resolveToken('--border'),
      });
    });

    // Decisions: [SFT-101] - Checkmark uses --done color
    it('Selected project checkmark uses --done token color', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={['proj-a']}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      const checkmark = document.querySelector(
        '[data-testid="project-item-proj-a"] [data-testid="project-checkmark"]'
      );
      expect(checkmark).toBeInTheDocument();
      expect(checkmark).toHaveStyle({
        color: resolveToken('--done'),
      });
    });

    // Decisions: [SFT-81] - Dropdown menu background and border tokens
    it('Dropdown menu uses --bg-card background and --border border', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByTestId('project-dropdown-menu')).toHaveStyle({
        backgroundColor: resolveToken('--bg-card'),
      });
      expect(screen.getByTestId('project-dropdown-menu')).toHaveStyle({
        borderColor: resolveToken('--border'),
      });
    });

  });

  // --- BUTTON CONTRACT (1 test) ---

  describe('button contract', () => {

    // Decisions: [BC-03, BC-01] - Dropdown trigger has explicit color and cursor (inactive state)
    it('ProjectSelector dropdown trigger has explicit color token per BC-03', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByTestId('project-selector')).toBeInTheDocument();
      const trigger = document.querySelector('[data-testid="project-selector"] button');
      expect(trigger).toHaveStyle({
        color: resolveToken('--text-secondary'),
      });
      expect(trigger).toHaveStyle({
        cursor: 'pointer',
      });
    });

  });

  // --- SEARCH AND SORT (3 tests) ---

  describe('search and sort', () => {

    it('Projects are listed in alphabetical order', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-c', name: 'Gamma' },
            { id: 'proj-a', name: 'Alpha' },
            { id: 'proj-b', name: 'Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      const items = screen.getAllByTestId(/^project-item-/);
      expect(items).toHaveLength(3);
      expect(items[0]).toHaveTextContent('Alpha');
      expect(items[1]).toHaveTextContent('Beta');
      expect(items[2]).toHaveTextContent('Gamma');
    });

    it('Typing in search input filters projects by name', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Alpha' },
            { id: 'proj-b', name: 'Beta' },
            { id: 'proj-c', name: 'Gamma' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      const searchInput = screen.getByTestId('project-search-input');
      await userEvent.type(searchInput, 'alp');
      const items = screen.getAllByTestId(/^project-item-/);
      expect(items).toHaveLength(1);
      expect(items[0]).toHaveTextContent('Alpha');
    });

    it('Search is cleared when dropdown closes', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Alpha' },
            { id: 'proj-b', name: 'Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      // Open dropdown and type search
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      await userEvent.type(screen.getByTestId('project-search-input'), 'alp');
      expect(screen.getAllByTestId(/^project-item-/)).toHaveLength(1);
      // Close dropdown
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.queryByTestId('project-dropdown-menu')).not.toBeInTheDocument();
      // Re-open -- search should be cleared, all items visible
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      expect(screen.getByTestId('project-search-input')).toHaveValue('');
      expect(screen.getAllByTestId(/^project-item-/)).toHaveLength(2);
    });

  });

  // --- SCROLL BEHAVIOR (2 tests) ---

  describe('scroll behavior', () => {

    // Decisions: [SFT-146, SFT-81] - Items container has maxHeight
    it('Dropdown items container has maxHeight 300px for scroll constraint', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      const scrollContainer = screen.getByTestId('project-items-scroll');
      expect(scrollContainer).toBeInTheDocument();
      expect(scrollContainer).toHaveStyle({ maxHeight: '300px' });
    });

    // Decisions: [SFT-146, SFT-81] - Items container has overflow-y auto
    it('Dropdown items container has overflow-y auto for scrolling', async () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      await userEvent.click(screen.getByTestId('project-dropdown-trigger'));
      const scrollContainer = screen.getByTestId('project-items-scroll');
      expect(scrollContainer).toBeInTheDocument();
      expect(scrollContainer).toHaveStyle({ overflowY: 'auto' });
    });

  });

  // --- CLEAR BUTTON (4 tests) ---

  describe('clear button', () => {

    // Decisions: [SFT-147] - Clear button visible when filter active
    it('Clear button appears on trigger when project filter is active', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={['proj-a']}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByTestId('project-clear-button')).toBeInTheDocument();
    });

    // Decisions: [SFT-147] - Clear button hidden when no filter
    it('Clear button is not rendered when no project filter is active', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={[]}
          onProjectChange={vi.fn()}
        />
      );
      expect(screen.getByText('All')).toBeInTheDocument();
      expect(screen.queryByTestId('project-clear-button')).not.toBeInTheDocument();
    });

    // Decisions: [SFT-147, SFT-05] - Clicking clear calls onProjectChange([])
    it('Clicking clear button calls onProjectChange with empty array', async () => {
      const onProjectChange = vi.fn();
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
            { id: 'proj-b', name: 'Project Beta' },
          ]}
          selectedProjectIds={['proj-a', 'proj-b']}
          onProjectChange={onProjectChange}
        />
      );
      await userEvent.click(screen.getByTestId('project-clear-button'));
      expect(onProjectChange).toHaveBeenCalledWith([]);
      // stopPropagation should prevent dropdown from opening
      expect(screen.queryByTestId('project-dropdown-menu')).not.toBeInTheDocument();
    });

    // Decisions: [SFT-147] - Clear button uses BC-04 tokens
    it('Clear button uses BC-04 tokens: textSecondary color, transparent bg, no border', () => {
      render(
        <ProjectSelector
          projects={[
            { id: 'proj-a', name: 'Project Alpha' },
          ]}
          selectedProjectIds={['proj-a']}
          onProjectChange={vi.fn()}
        />
      );
      const clearBtn = screen.getByTestId('project-clear-button');
      expect(clearBtn).toBeInTheDocument();
      expect(clearBtn).toHaveStyle({
        color: resolveToken('--text-secondary'),
      });
      expect(clearBtn).toHaveStyle({
        background: 'transparent',
      });
      expect(clearBtn).toHaveStyle({
        border: 'none',
      });
    });

  });

});
