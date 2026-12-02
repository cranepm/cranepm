// TaskCard.test.tsx
// Generated from taskcard-test-specs.yaml
// Decision document: decisions-taskcard.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import React from 'react';
import TaskCard from '../../src/components/TaskCard';
import { resolveToken } from '../test-utils/tokens';
import { useDashboardContext } from '../../src/context/DashboardContext';
import { makeTask, makeProject } from '../fixtures/factories';

vi.mock('../../src/context/DashboardContext', () => ({
  useDashboardContext: vi.fn(),
}));

vi.mock('../../src/components/MathText', () => ({
  default: ({ children }: { children?: React.ReactNode }) => (
    <span data-testid="MathText">{children}</span>
  ),
}));

vi.mock('../../src/components/TypeIcon', () => ({
  default: ({ domain, type, size, strokeWidth, color }: { domain: string; type: string; size?: number; strokeWidth?: number; color?: string }) => (
    <span data-testid="mock-type-icon" data-domain={domain} data-type={type} data-size={size} data-stroke-width={strokeWidth} data-color={color} />
  ),
}));

function renderTaskCard(props: Record<string, any>, contextOverrides: Record<string, any> = {}) {
  // makeTask fills every contract field the inline task object does not give.
  const task = makeTask({ ...props.task });
  const mockContext = {
    humanName: 'Alex',
    isSummary: vi.fn(() => false),
    getChildren: vi.fn(() => []),
    getProjectById: vi.fn(() => null),
    ...contextOverrides,
  };
  (useDashboardContext as any).mockReturnValue(mockContext);
  return { ...render(<TaskCard {...({ ...props, task } as any)} />), mockContext };
}

describe('TaskCard', () => {

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- LEAF TASK RENDERING (5 tests) ---

  describe('leaf task rendering', () => {

    // tc_leaf_renders_task_name | Decisions: [TC-01, TC-17]
    it('Leaf task displays the task description as visible text', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 45 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByTestId('task-card-p1-t1')).toBeInTheDocument();
      expect(screen.getByText('Write unit tests')).toBeInTheDocument();
    });

    // tc_depth_indentation | Decisions: [TC-12, TC-44]
    // the card is indented, not its text; content keeps the root card's gap.
    it('TaskCard indents the whole card 20px per depth level and keeps 12px inner padding', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Nested task', status: 'not_started', type: 'code', hours: 4.0, percentComplete: 0 },
        isSelected: false,
        onClick,
        depth: 3,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Nested task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ marginLeft: '60px', paddingLeft: '12px' });
    });

    // tc_katex_in_name_field | Decisions: [TC-05]
    it('KaTeX math notation in task name renders via MathText component', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Fix $\\chi^2$ calculation', status: 'in_progress', type: 'code', hours: 16.0, percentComplete: 30 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByTestId('task-card-p1-t1')).toBeInTheDocument();
      expect(within(screen.getByTestId('task-card-description-p1-t1')).getByTestId('MathText')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveTextContent('Fix');
    });

    describe('edge cases', () => {

      // tc_depth_zero_no_indent | Decisions: [TC-12, TC-44]
      it('TaskCard at depth 0 has base 12px left padding (no depth indent)', () => {
        const onClick = vi.fn();
          renderTaskCard({
          task: { id: 'p1-t1', project: 'p1', title: 'Root task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
          isSelected: false,
          onClick,
          depth: 0,
        }, {
          isSummary: vi.fn(() => false),
          getChildren: vi.fn(() => []),
        });
        expect(screen.getByText('Root task')).toBeInTheDocument();
        expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ marginLeft: '0px', paddingLeft: '12px' });
      });

    });

  });

  // --- NAME FIELD FALLBACK (2 tests) ---


  // --- SUMMARY TASK RENDERING (4 tests) ---

  describe('summary task rendering', () => {

    // tc_summary_variant_from_context | Decisions: [TC-11]
    it('TaskCard renders summary variant when isSummary returns true', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-g1', project: 'p1', title: 'Sprint 1', status: 'in_progress', type: 'paperwork', hours: 80.0, percentComplete: 65 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => true),
        getChildren: vi.fn(() => [{ id: 'p1-t1' }, { id: 'p1-t2' }, { id: 'p1-t3' }]),
      });
      expect(screen.getByText('Sprint 1')).toBeInTheDocument();
    });

    // tc_summary_child_count | Decisions: [TC-16]
    it("Summary task displays count-based completion as '{complete}/{total} tasks'", () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-g1', project: 'p1', title: 'Sprint 1', status: 'in_progress', type: 'paperwork', hours: 80.0, percentComplete: 65 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => true),
        getChildren: vi.fn(() => [{ id: 'p1-t1', status: 'done' }, { id: 'p1-t2', status: 'in_progress' }, { id: 'p1-t3', status: 'not_started' }]),
      });
      expect(screen.getByText('Sprint 1')).toBeInTheDocument();
      expect(screen.getByText('1/3 tasks')).toBeInTheDocument();
    });

    // tc_summary_progress_display | Decisions: [TC-15]
    it('Summary task displays progress bar (no percent text) at percentComplete width', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-g1', project: 'p1', title: 'Sprint 1', status: 'in_progress', type: 'paperwork', hours: 80.0, percentComplete: 65 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => true),
        getChildren: vi.fn(() => [{ id: 'p1-t1', status: 'done' }, { id: 'p1-t2', status: 'in_progress' }, { id: 'p1-t3', status: 'not_started' }]),
      });
      const progressSection = screen.getByTestId('task-card-progress-section-p1-g1');
      const progressBar = within(progressSection).getByTestId('progressbar');
      expect(progressBar).toBeInTheDocument();
      expect(progressBar).toHaveAttribute('data-size', 'tiny');
      const fill = within(progressSection).getByTestId('coverage-fill');
      expect(fill).toHaveStyle({ width: '65%' });
      expect(screen.queryByText('65%')).not.toBeInTheDocument();
    });


  });

  // tc_leaf_task_progress_bar | Decisions: [TC-15]
  it('Leaf task displays a progress bar at its percentComplete', () => {
    renderTaskCard({
      task: { id: 'p1-t1', project: 'p1', title: 'Coding task', status: 'in_progress', type: 'code', hours: 40.0, percentComplete: 30 },
      isSelected: false,
      onClick: vi.fn(),
      depth: 0,
    }, {
      isSummary: vi.fn(() => false),
      getChildren: vi.fn(() => []),
    });
    const progressSection = screen.getByTestId('task-card-progress-section-p1-t1');
    const progressBar = within(progressSection).getByTestId('progressbar');
    expect(progressBar).toBeInTheDocument();
    const fill = within(progressSection).getByTestId('coverage-fill');
    expect(fill).toHaveStyle({ width: '30%' });
  });

  // --- INTERACTION: CLICK AND KEYBOARD (5 tests) ---

  describe('interaction: click and keyboard', () => {

    // tc_body_click_calls_onclick | Decisions: [TC-09]
    it('Clicking the task body calls onClick with the task ID', async () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Design review', status: 'in_progress', type: 'code', hours: 16.0, percentComplete: 25 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      await userEvent.click(screen.getByTestId('task-card-body-p1-t1'));
      expect(onClick).toHaveBeenCalledWith('p1-t1');
    });

    // tc_enter_key_selects_task | Decisions: [TC-08]
    it('Pressing Enter on a focused TaskCard calls onClick with the task ID', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write docs', status: 'not_started', type: 'code', hours: 8.0, percentComplete: 0 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      fireEvent.keyDown(screen.getByTestId('task-card-p1-t1'), { key: 'Enter' });
      expect(onClick).toHaveBeenCalledWith('p1-t1');
    });

    // tc_space_key_selects_task | Decisions: [TC-08]
    it('Pressing Space on a focused TaskCard calls onClick with the task ID', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Code review', status: 'in_progress', type: 'code', hours: 4.0, percentComplete: 75 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      fireEvent.keyDown(screen.getByTestId('task-card-p1-t1'), { key: ' ' });
      expect(onClick).toHaveBeenCalledWith('p1-t1');
    });

    // tc_focus_visible_ring | Decisions: [TC-08]
    it('Focused TaskCard displays visible focus ring via focus-visible class', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Focused task', status: 'not_started', type: 'code', hours: 8.0, percentComplete: 0 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      screen.getByTestId('task-card-p1-t1').focus();
      expect(screen.getByText('Focused task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveClass('focus-visible');
    });

  });

  // --- VARIANT DETECTION EDGE CASES (2 tests) ---

  describe('variant detection edge cases', () => {

    describe('edge cases', () => {

      // tc_unknown_task_id_defaults_to_leaf | Decisions: [TC-11]
      it('Unknown task ID produces leaf variant when isSummary returns false', () => {
        const onClick = vi.fn();
          renderTaskCard({
          task: { id: 'p1-unknown', project: 'p1', title: 'Unknown task', status: 'not_started', type: 'code', hours: 4.0, percentComplete: 0 },
          isSelected: false,
          onClick,
          depth: 0,
        }, {
          isSummary: vi.fn(() => false),
          getChildren: vi.fn(() => []),
        });
        expect(screen.getByText('Unknown task')).toBeInTheDocument();
      });

      // tc_no_onclick_body_click_noop | Decisions: [TC-09]
      it('Clicking body when onClick is not provided does not throw', async () => {
        renderTaskCard({
          task: { id: 'p1-t1', project: 'p1', title: 'No handler task', status: 'not_started', type: 'code', hours: 8.0, percentComplete: 0 },
          isSelected: false,
          depth: 0,
        }, {
          isSummary: vi.fn(() => false),
          getChildren: vi.fn(() => []),
        });
        await userEvent.click(screen.getByTestId('task-card-body-p1-t1'));
        expect(screen.getByText('No handler task')).toBeInTheDocument();
        expect(() => screen.getByTestId('task-card-p1-t1')).not.toThrow();
      });

    });

  });

  // --- VISUAL: STATUS ICON COLORS via TypeIcon (4 tests) ---

  describe('visual: status icon colors', () => {

    // tc_visual_status_icon_in_progress | Decisions: [TC-50, VE-02, XC-03]
    it('In-progress task TypeIcon receives --in-progress color via statusColors', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Active task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Active task')).toBeInTheDocument();
      expect(screen.getByTestId('mock-type-icon')).toHaveAttribute('data-color', resolveToken('--in-progress'));
    });


    // tc_visual_status_icon_complete | Decisions: [TC-50, VE-02, XC-03]
    it('Done task TypeIcon receives --done color via statusColors', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Done task', status: 'done', type: 'code', hours: 8.0, percentComplete: 100 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Done task')).toBeInTheDocument();
      expect(screen.getByTestId('mock-type-icon')).toHaveAttribute('data-color', resolveToken('--done'));
    });

    // tc_visual_status_icon_pending | Decisions: [TC-50, VE-02, XC-03]
    it('Not-started task TypeIcon receives --not-started color via statusColors', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Waiting task', status: 'not_started', type: 'code', hours: 8.0, percentComplete: 0 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Waiting task')).toBeInTheDocument();
      expect(screen.getByTestId('mock-type-icon')).toHaveAttribute('data-color', resolveToken('--not-started'));
    });

  });

  // --- VISUAL: SELECTION AND HOVER (2 tests) ---

  describe('visual: selection and hover', () => {

    // tc_visual_selected_border | Decisions: [TC-52, XC-02]
    it('Selected TaskCard border-color uses --selection token (no boxShadow)', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Selected task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 45 },
        isSelected: true, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Selected task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ borderColor: resolveToken('--selection') });
    });

    // tc_visual_hover_background | Decisions: [TC-10, TC-53]
    it('Hovered TaskCard applies --bg-hover background (border unchanged)', async () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Hover target', status: 'not_started', type: 'code', hours: 4.0, percentComplete: 0 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      await userEvent.hover(screen.getByTestId('task-card-p1-t1'));
      expect(screen.getByText('Hover target')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ backgroundColor: resolveToken('--bg-hover') });
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ borderColor: resolveToken('--border') });
    });

    // tc_hover_off_restores_border REMOVED — v4.0 has no 'unhover' action.
    // Default bg (--bg-card) verified by tc_default_background_bg_card.

  });

  // --- VISUAL: TYPE BADGE COLORS (2 tests) ---
  // TC-51: All type badges use --text-secondary uniformly (no per-type colors)

  describe('visual: type badge colors', () => {

    // tc_visual_type_badge_neutral_color | Decisions: [TC-51, VE-02]
    it('Type badge text uses --text-secondary token uniformly (not per-type colors)', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Code task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('code')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-type-badge-p1-t1')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

    // tc_visual_type_badge_second_type | Decisions: [TC-51, VE-02]
    it('Different task type also uses --text-secondary (confirms uniformity)', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Review task', status: 'not_started', type: 'review', hours: 2.0, percentComplete: 0 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('review')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-type-badge-p1-t1')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });


  });

  // --- CARD LAYOUT: STRUCTURAL STYLING (4 tests) ---

  describe('card layout: structural styling', () => {

    // tc_card_max_width | Decisions: [TC-18]
    it('TaskCard has max-width: 400px', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Max width task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Max width task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ maxWidth: '400px' });
    });

    // tc_card_transition | Decisions: [TC-19, XC-07]
    it('TaskCard applies transition for background-color and border-color at 0.15s', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Transition task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Transition task')).toBeInTheDocument();
      const style = screen.getByTestId('task-card-p1-t1').getAttribute('style') ?? '';
      expect(style).toContain('background-color 0.15s');
      expect(style).toContain('border-color 0.15s');
    });

    // tc_card_border_radius | Decisions: [TC-21]
    it('TaskCard has border-radius: 6px', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Rounded card', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Rounded card')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ borderRadius: '6px' });
    });

    // tc_card_margin_bottom | Decisions: [TC-27]
    it('TaskCard has margin-bottom: 8px for list spacing', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Spaced card', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Spaced card')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ marginBottom: '8px' });
    });

  });

  // --- CARD LAYOUT: PADDING (1 test) ---

  describe('card layout: padding', () => {

    // tc_card_padding | Decisions: [TC-20, TC-12, TC-44]
    it('TaskCard has 12px padding on every side at any depth (the card itself is indented)', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Padded card', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 2,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Padded card')).toBeInTheDocument();
      const card = screen.getByTestId('task-card-p1-t1');
      expect(card).toHaveStyle({ paddingTop: '12px' });
      expect(card).toHaveStyle({ paddingRight: '12px' });
      expect(card).toHaveStyle({ paddingBottom: '12px' });
      expect(card).toHaveStyle({ paddingLeft: '12px', marginLeft: '40px' });
    });

  });

  // --- CARD CONTENT: DESCRIPTION AND META ROW (2 tests) ---

  describe('card content: description and meta row', () => {

    // tc_description_row_indent | Decisions: [TC-22]
    it('The title heads the card beside its icon, and the meta row has margin-left: 20px', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Indented content', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Indented content')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-header-p1-t1')).toContainElement(screen.getByTestId('task-card-description-p1-t1'));
      expect(screen.getByTestId('task-card-meta-row-p1-t1')).toHaveStyle({ marginLeft: '20px' });
    });

    // tc_description_font_size_and_color | Decisions: [TC-26]
    it('Description text uses font-size: 14px and --text-primary color', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Styled description', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Styled description')).toBeInTheDocument();
      const desc = screen.getByTestId('task-card-description-p1-t1');
      expect(desc).toHaveStyle({ fontSize: '14px' });
      expect(desc).toHaveStyle({ color: resolveToken('--text-primary') });
    });

  });

  // --- CARD CONTENT: TASK ID AND META ROW (2 tests) ---

  describe('card content: task ID and meta row', () => {

    // The views lead with the title; the card shows no id.
    it('The card is headed by the title and shows no id', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'ID styled task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByTestId('task-card-header-p1-t1')).toHaveTextContent('ID styled task');
      expect(screen.queryByText('p1-t1')).toBeNull();
      expect(screen.getByTestId('task-card-p1-t1').textContent).not.toContain('p1-t1');
    });

    // tc_meta_row_font_size | Decisions: [TC-25]
    it('Meta row uses font-size: 12px', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Meta row task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Meta row task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-meta-row-p1-t1')).toHaveStyle({ fontSize: '12px' });
    });

  });

  // --- CARD CONTENT: TYPE BADGE CONTAINER (1 test) ---

  describe('card content: type badge container', () => {

    // tc_type_badge_container_styling | Decisions: [TC-51, TC-25]
    it('Type badge has --bg-row-alt background, padding 2px 8px, border-radius 4px, font-size 11px', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Badge styled task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('code')).toBeInTheDocument();
      const badge = screen.getByTestId('task-card-type-badge-p1-t1');
      expect(badge).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
      expect(badge).toHaveStyle({ padding: '2px 8px' });
      expect(badge).toHaveStyle({ borderRadius: '4px' });
      expect(badge).toHaveStyle({ fontSize: '11px' });
    });

  });

  // --- DMS TRACEABILITY: DESCRIPTION FIELD NAMING (1 test) ---

  describe('DMS traceability: description field naming', () => {

    // tc_uses_description_not_title | Decisions: [DMS-13, TC-01, TC-17]
    it('TaskCard renders the task title', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Task using description field', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Task using description field')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toBeInTheDocument();
    });

  });

  // --- VISUAL: DURATION DISPLAY (3 tests) ---

  describe('visual: duration display', () => {

    // tc_visual_duration_display_format | Decisions: [TC-28, TC-37]
    it("Duration element in meta row shows task duration in '{N}h' format", () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Duration task', status: 'in_progress', type: 'code', hours: 14.0, percentComplete: 30 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByTestId('task-card-duration-p1-t1')).toBeInTheDocument();
      expect(screen.getByText('14h')).toBeInTheDocument();
    });

    // tc_visual_duration_text_secondary | Decisions: [TC-28, TC-36, TC-37]
    it('Duration text uses --text-secondary color token', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Secondary duration', status: 'done', type: 'code', hours: 5.0, percentComplete: 100 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('5h')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-duration-p1-t1')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

  });

  // tc_visual_status_icon_sizing REMOVED — TC-29 superseded by TC-50.
  // tc_visual_selected_glow REMOVED — TC-30 superseded by TC-52.

  // --- VISUAL: SELECTION BACKGROUND (1 test) ---

  describe('visual: selection background', () => {

    // tc_visual_selected_background | Decisions: [TC-52, XC-02]
    it('Selected TaskCard applies --bg-selected background color', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Selected bg task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 45 },
        isSelected: true, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Selected bg task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ backgroundColor: resolveToken('--bg-selected') });
    });

  });

  // --- VISUAL: HEADER FLEX LAYOUT (1 test) ---

  describe('visual: header flex layout', () => {

    // tc_header_flex_layout | Decisions: [TC-04]
    it('Card header row uses display flex, align-items center, gap 8px, margin-bottom 8px', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Header layout task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Header layout task')).toBeInTheDocument();
      const header = screen.getByTestId('task-card-header-p1-t1');
      expect(header).toHaveStyle({ display: 'flex' });
      expect(header).toHaveStyle({ alignItems: 'center' });
      expect(header).toHaveStyle({ gap: '8px' });
      expect(header).toHaveStyle({ marginBottom: '8px' });
    });

  });

  // REMOVED: status icon shapes (3 tests) — TC-03/07/32 superseded by TC-50
  // REMOVED: status icon flex-shrink (1 test) — TC-07 superseded by TC-50

  // --- VISUAL: META ROW FLEX LAYOUT AND DESCRIPTION SPACING (1 test) ---

  describe('visual: meta row flex layout and description spacing', () => {

    // tc_meta_row_flex_layout | Decisions: [TC-28]
    it('Meta row uses display flex, align-items center, gap 16px; the title\'s header has margin-bottom 8px', () => {
      const onClick = vi.fn();
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Flex meta task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick,
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Flex meta task')).toBeInTheDocument();
      const metaRow = screen.getByTestId('task-card-meta-row-p1-t1');
      expect(metaRow).toHaveStyle({ display: 'flex' });
      expect(metaRow).toHaveStyle({ alignItems: 'center' });
      expect(metaRow).toHaveStyle({ gap: '16px' });
      expect(screen.getByTestId('task-card-header-p1-t1')).toHaveStyle({ marginBottom: '8px' });
    });

  });

  // --- MOCKUP ALIGNMENT: HEADER FLEX CSS (1 test) ---

  describe('mockup alignment: header flex CSS', () => {

    // tc_header_flex_css_implementation | Decisions: [TC-31]
    it('Card header container uses explicit CSS flexbox per TC-31 implementation requirement', () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Header flex CSS task', status: 'done', type: 'code', hours: 4.0, percentComplete: 100 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Header flex CSS task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-header-p1-t2')).toHaveStyle({ display: 'flex' });
      expect(screen.getByTestId('task-card-header-p1-t2')).toHaveStyle({ gap: '8px' });
    });

  });

  // REMOVED: status icon shapes per TC-32 (2 tests) — TC-32/TC-40 superseded by TC-50

  // --- MOCKUP ALIGNMENT: META ROW FLEX CSS (1 test) ---

  describe('mockup alignment: meta row flex CSS', () => {

    // tc_meta_row_flex_css_implementation | Decisions: [TC-33, TC-60]
    it('Meta row container uses explicit CSS flexbox per TC-33 implementation requirement', () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Meta flex CSS task', status: 'in_progress', type: 'code', hours: 12.0, percentComplete: 55 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Meta flex CSS task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-meta-row-p1-t2')).toHaveStyle({ display: 'flex' });
      expect(screen.getByTestId('task-card-meta-row-p1-t2')).toHaveStyle({ gap: '16px' });
      expect(screen.getByTestId('task-card-meta-row-p1-t2')).toHaveStyle({ flexWrap: 'wrap' });
      expect(screen.getByTestId('task-card-meta-row-p1-t2')).toHaveStyle({ rowGap: '4px' });
    });

  });

  // --- MOCKUP ALIGNMENT: TYPE BADGE BACKGROUND (1 test) ---

  describe('mockup alignment: type badge background', () => {

    // tc_type_badge_bg_explicit | Decisions: [TC-51, TC-25]
    it('Type badge has explicit --bg-row-alt background (not inherited from parent)', () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Badge bg explicit', status: 'in_progress', type: 'papers', hours: 16.0, percentComplete: 40 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('papers')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-type-badge-p1-t2')).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
    });

  });

  // --- MOCKUP ALIGNMENT: DESCRIPTION MARGIN-BOTTOM (1 test) ---

  describe('mockup alignment: description margin-bottom', () => {

    // tc_description_bottom_margin | Decisions: [TC-35]
    it('The title\'s header row has margin-bottom: 8px per TC-35', () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Spaced description text', status: 'done', type: 'code', hours: 6.0, percentComplete: 100 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Spaced description text')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-header-p1-t2')).toHaveStyle({ marginBottom: '8px' });
    });

  });

  // --- MOCKUP ALIGNMENT: DURATION TEXT COLOR (1 test) ---

  describe('mockup alignment: duration text color', () => {

    // tc_duration_color_text_secondary | Decisions: [TC-36]
    it('Duration uses --text-secondary (brighter), not --text-muted (dimmer) per TC-36', () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Duration color check', status: 'in_progress', type: 'code', hours: 10.0, percentComplete: 35 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Duration color check')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-duration-p1-t2')).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

  });

  // --- MOCKUP ALIGNMENT: DURATION HOURS FORMAT (5 tests) ---

  describe('mockup alignment: duration hours format', () => {

    // tc_duration_format_hours_whole | Decisions: [TC-37]
    it("Whole-number duration displays as hours with 'h' suffix (e.g., '8h')", () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Hours format task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByTestId('task-card-duration-p1-t2')).toBeInTheDocument();
      expect(screen.getByText('8h')).toBeInTheDocument();
    });

    // tc_duration_format_hours_fractional | Decisions: [TC-37]
    it("Fractional duration displays with one decimal and 'h' suffix (e.g., '2.5h')", () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Fractional hours task', status: 'not_started', type: 'papers', hours: 2.5, percentComplete: 0 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByTestId('task-card-duration-p1-t2')).toBeInTheDocument();
      expect(screen.getByText('2.5h')).toBeInTheDocument();
    });

    // tc_duration_format_not_days | Decisions: [TC-37]
    it("Duration uses hours suffix 'h', not days suffix 'd'", () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Not days format', status: 'in_progress', type: 'code', hours: 24.0, percentComplete: 50 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('24h')).toBeInTheDocument();
      expect(screen.queryByText('24d')).not.toBeInTheDocument();
    });

    describe('edge cases', () => {

      // tc_duration_format_hours_sub_day | Decisions: [TC-37]
      it('Sub-day duration (0.5h) displays correctly without rounding or day conversion', () => {
        renderTaskCard({
          task: { id: 'p1-t2', project: 'p1', title: 'Sub-day duration task', status: 'in_progress', type: 'conference', hours: 0.5, percentComplete: 0 },
          isSelected: false,
          onClick: vi.fn(),
          depth: 0,
        }, {
          isSummary: vi.fn(() => false),
          getChildren: vi.fn(() => []),
        });
        expect(screen.getByTestId('task-card-duration-p1-t2')).toBeInTheDocument();
        expect(screen.getByText('0.5h')).toBeInTheDocument();
      });

      // tc_duration_format_no_trailing_decimal | Decisions: [TC-37]
      it("Whole-number duration omits trailing .0 (e.g., '16h' not '16.0h')", () => {
        renderTaskCard({
          task: { id: 'p1-t2', project: 'p1', title: 'No decimal trailing', status: 'not_started', type: 'paperwork', hours: 16.0, percentComplete: 10 },
          isSelected: false,
          onClick: vi.fn(),
          depth: 0,
        }, {
          isSummary: vi.fn(() => false),
          getChildren: vi.fn(() => []),
        });
        expect(screen.getByText('16h')).toBeInTheDocument();
        expect(screen.queryByText('16.0h')).not.toBeInTheDocument();
      });

    });

  });

  // REMOVED: selection shadow 20% (1 test) — TC-38 superseded by TC-52
  // REMOVED: pending hollow full CSS (2 tests) — TC-40/TC-32 superseded by TC-50

  // --- VISUAL: DEFAULT BACKGROUND AND BASE BORDER (2 tests) ---

  describe('visual: default background and base border', () => {

    // tc_default_background_bg_card | Decisions: [TC-42]
    it('Non-selected TaskCard has --bg-card background color', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Default bg task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Default bg task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
    });

    // tc_base_border_token | Decisions: [TC-43, TC-53]
    it('Non-hovered, non-selected TaskCard has 2px solid --border border', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Base border task', status: 'not_started', type: 'code', hours: 4.0, percentComplete: 0 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Base border task')).toBeInTheDocument();
      const card = screen.getByTestId('task-card-p1-t1');
      expect(card).toHaveStyle({ borderColor: resolveToken('--border') });
      expect(card).toHaveStyle({ borderWidth: '2px' });
      expect(card).toHaveStyle({ borderStyle: 'solid' });
    });

  });

  // --- VISUAL: DEPTH PADDING FORMULA (2 tests) ---

  describe('visual: depth padding formula', () => {

    // tc_depth_zero_base_padding | Decisions: [TC-44]
    it('TaskCard at depth 0 has paddingLeft 12px (base padding, no depth indent)', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Depth zero task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Depth zero task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ paddingLeft: '12px' });
    });

    // tc_depth_one_padding | Decisions: [TC-44, TC-12]
    it('TaskCard at depth 1 is indented 20px and keeps 12px inner padding', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Depth one task', status: 'not_started', type: 'code', hours: 6.0, percentComplete: 10 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 1,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
      });
      expect(screen.getByText('Depth one task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ paddingLeft: '12px', marginLeft: '20px' });
    });

  });

  // --- MILESTONE DIAMOND RENDERING (2 tests) ---

  describe('milestone diamond rendering', () => {

    // tc_milestone_diamond_rendering | Decisions: [TC-50, VE-05]
    it('Milestone task (milestone flag) renders diamond span, not TypeIcon', () => {
      renderTaskCard({
        task: { id: 'p1-m1', project: 'p1', title: 'Phase 1 gate', status: 'not_started', type: 'paperwork', hours: 0, milestone: true, percentComplete: 0 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Phase 1 gate')).toBeInTheDocument();
      const icon = screen.getByTestId('task-card-status-icon-p1-m1');
      expect(icon).toBeInTheDocument();
      expect(screen.getByText('\u25C6')).toBeInTheDocument();
      expect(icon).toHaveStyle({ fontSize: '14px' });
    });

    // tc_milestone_diamond_preserves_status_color | Decisions: [TC-50, VE-02]
    it('Milestone diamond span uses the correct status color', () => {
      renderTaskCard({
        task: { id: 'p1-m1', project: 'p1', title: 'In-progress milestone', status: 'in_progress', type: 'code', hours: 0, milestone: true, percentComplete: 0 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('In-progress milestone')).toBeInTheDocument();
      const icon = screen.getByTestId('task-card-status-icon-p1-m1');
      expect(icon).toHaveStyle({ color: resolveToken('--in-progress') });
    });

  });

  // --- CRITICAL PATH INDICATOR (3 tests) ---

  describe('critical path indicator', () => {

    // tc_critical_path_border_left | Decisions: [TC-55, XC-04]
    it('Critical path task has border-left 3px solid --critical-path', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Critical task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50, critical: true },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Critical task')).toBeInTheDocument();
      const card = screen.getByTestId('task-card-p1-t1');
      expect(card).toHaveStyle({ borderLeftColor: resolveToken('--critical-path') });
      expect(card).toHaveStyle({ borderLeftWidth: '3px' });
    });

    // tc_non_critical_no_border_left | Decisions: [TC-55]
    it('Non-critical task has no pink border-left accent', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Normal task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Normal task')).toBeInTheDocument();
      const card = screen.getByTestId('task-card-p1-t1');
      expect(card).toHaveStyle({ borderLeftColor: resolveToken('--border') });
      expect(card).toHaveStyle({ borderLeftWidth: '2px' });
    });

    // tc_selected_critical_compound | Decisions: [TC-52, TC-55]
    it('Selected + critical path: pink left border + yellow other 3 borders', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Selected CP task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50, critical: true },
        isSelected: true, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Selected CP task')).toBeInTheDocument();
      const card = screen.getByTestId('task-card-p1-t1');
      expect(card).toHaveStyle({ borderLeftColor: resolveToken('--critical-path') });
      expect(card).toHaveStyle({ borderRightColor: resolveToken('--selection') });
      expect(card).toHaveStyle({ borderTopColor: resolveToken('--selection') });
    });

  });

  // --- TYPEICON COMPOSITION (2 tests) ---

  describe('TypeIcon composition', () => {

    // tc_typeicon_in_header | Decisions: [TC-50, VE-03, VE-07]
    it('TypeIcon renders in header with domain=task, type=task.type, size=14, strokeWidth=3', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Icon composition task', status: 'in_progress', type: 'analysis', hours: 8.0, percentComplete: 50 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Icon composition task')).toBeInTheDocument();
      const icon = screen.getByTestId('mock-type-icon');
      expect(icon).toHaveAttribute('data-domain', 'task');
      expect(icon).toHaveAttribute('data-type', 'analysis');
      expect(icon).toHaveAttribute('data-size', '14');
      expect(icon).toHaveAttribute('data-stroke-width', '3');
    });

    // tc_typeicon_type_propagation | Decisions: [TC-50, VE-06]
    it('TypeIcon receives different type values correctly (type prop not hardcoded)', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Review type task', status: 'done', type: 'review', hours: 4.0, percentComplete: 100 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Review type task')).toBeInTheDocument();
      expect(screen.getByTestId('mock-type-icon')).toHaveAttribute('data-type', 'review');
    });

  });

  // --- CURSOR POINTER (1 test) ---

  describe('cursor pointer', () => {

    // tc_cursor_pointer | Decisions: [TC-54]
    it('TaskCard has cursor: pointer on card container', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Clickable task', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 50 },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      expect(screen.getByText('Clickable task')).toBeInTheDocument();
      expect(screen.getByTestId('task-card-p1-t1')).toHaveStyle({ cursor: 'pointer' });
    });

  });

  // --- PROGRESS SECTION ALIGNMENT (1 test) ---

  describe('progress section alignment', () => {

    // tc_progress_section_margin_left | Decisions: [TC-47, TC-22]
    it('Summary progress section has margin-left 20px matching description and meta rows', () => {
      renderTaskCard({
        task: { id: 'p1-g1', project: 'p1', title: 'Sprint 1', status: 'in_progress', type: 'paperwork', hours: 80.0, percentComplete: 55 },
        isSelected: false,
        onClick: vi.fn(),
        depth: 0,
      }, {
        isSummary: vi.fn(() => true),
        getChildren: vi.fn(() => [{ id: 'p1-t1', status: 'done' }]),
      });
      const progressSection = screen.getByTestId('task-card-progress-section-p1-g1');
      expect(progressSection).toHaveStyle({ marginLeft: '20px' });
    });

  });

  // --- EXECUTOR BADGE RENDERING (5 tests) ---

  describe('executor badge rendering', () => {

    // tc_executor_badge_human_task | Decisions: [TC-56, TC-58, DMS-48, XC-08, XC-09]
    it('A task the human owns renders the owner badge as the person icon, never the name', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Review paper', status: 'in_progress', type: 'papers', hours: 40.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      const badge = screen.getByTestId('task-card-owner-badge-p1-t1');
      expect(badge.querySelector('svg')).toHaveAttribute('data-work-class', 'human');
      expect(badge).toHaveTextContent('');
    });

    // tc_executor_badge_agent_task | Decisions: [TC-56, TC-58, DMS-48, XC-08, XC-09]
    it('Unattended agent work renders the owner badge as the bot icon', () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Run analysis', status: 'not_started', type: 'analysis', hours: 8.0, percentComplete: 0, critical: false, owner: 'agents' },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      const badge = screen.getByTestId('task-card-owner-badge-p1-t2');
      expect(badge.querySelector('svg')).toHaveAttribute('data-work-class', 'unattended');
      expect(badge).toHaveTextContent('');
    });



    // tc_executor_badge_position_in_meta_row | Decisions: [TC-56, TC-33, TC-28]
    it('Owner badge renders in meta row after duration, before summary child count', () => {
      renderTaskCard({
        task: { id: 'p1-g1', project: 'p1', title: 'Sprint 1', status: 'in_progress', type: 'paperwork', hours: 80.0, percentComplete: 50, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, {
        isSummary: vi.fn(() => true),
        getChildren: vi.fn(() => [{ id: 'p1-t1', status: 'done' }, { id: 'p1-t2', status: 'in_progress' }]),
      });
      const metaRow = screen.getByTestId('task-card-meta-row-p1-g1');
      expect(metaRow).toBeInTheDocument();
      expect(screen.getByTestId('task-card-duration-p1-g1')).toBeInTheDocument();
      const badge = screen.getByTestId('task-card-owner-badge-p1-g1');
      expect(badge.querySelector('svg')).toHaveAttribute('data-work-class', 'human');
    });

    // A group carries no type and occupies no role, so its card shows neither badge.
    it('A group renders no owner badge and no type badge', () => {
      renderTaskCard({
        task: { id: 'p1-g2', kind: 'group', project: 'p1', title: 'Sprint 2', status: 'in_progress', type: null, owner: null,
                acceptanceCriteria: null, hours: 80.0, percentComplete: 50, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, {
        isSummary: vi.fn(() => true),
        getChildren: vi.fn(() => [{ id: 'p1-t1', status: 'done' }]),
      });
      expect(screen.getByTestId('task-card-meta-row-p1-g2')).toBeInTheDocument();
      expect(screen.queryByTestId('task-card-owner-badge-p1-g2')).toBeNull();
      expect(screen.queryByTestId('task-card-type-badge-p1-g2')).toBeNull();
    });

  });

  // --- EXECUTOR BADGE STYLING (3 tests) ---

  describe('executor badge styling', () => {

    // tc_executor_badge_font_size | Decisions: [TC-56, XC-05]
    it('Owner badge uses 11px font-size per XC-05 badge typography role', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Review paper', status: 'in_progress', type: 'papers', hours: 40.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      const badge = screen.getByTestId('task-card-owner-badge-p1-t1');
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveStyle({ fontSize: '11px' });
    });

    // tc_executor_badge_bg_and_text_color | Decisions: [TC-56, TC-51]
    it('Owner badge uses bgRowAlt background and textSecondary text color', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Review paper', status: 'in_progress', type: 'papers', hours: 40.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      const badge = screen.getByTestId('task-card-owner-badge-p1-t1');
      expect(badge).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
      expect(badge).toHaveStyle({ color: resolveToken('--text-secondary') });
    });

    // tc_executor_badge_padding_and_radius | Decisions: [TC-56, TC-51]
    it('Owner badge has padding 2px 8px and border-radius 4px', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Review paper', status: 'in_progress', type: 'papers', hours: 40.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      });
      const badge = screen.getByTestId('task-card-owner-badge-p1-t1');
      expect(badge).toHaveStyle({ padding: '2px 8px' });
      expect(badge).toHaveStyle({ borderRadius: '4px' });
    });

  });

  // --- EXECUTOR BADGE REDUNDANCY EVIDENCE (4 tests) ---


  // --- PROJECT BADGE RENDERING (4 tests) ---

  describe('project badge rendering', () => {

    // tc_project_badge_renders | Decisions: [TC-59, DMS-60]
    it('Project badge element exists in meta row with correct test ID', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
        getProjectById: vi.fn(() => makeProject({ id: 'p1', name: 'Alpha Project', category: 'research' })),
      });
      const badge = screen.getByTestId('task-card-project-badge-p1-t1');
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveAttribute('data-testid', 'task-card-project-badge-p1-t1');
    });

    // tc_project_badge_shows_project_name | Decisions: [TC-59, DMS-29, DMS-60]
    it('Project badge displays full project name when no abbreviations exist', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
        getProjectById: vi.fn(() => makeProject({ id: 'p1', name: 'Alpha Project', category: 'research' })),
      });
      const badge = screen.getByTestId('task-card-project-badge-p1-t1');
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveTextContent('Alpha Project');
    });



  });

  // --- PROJECT BADGE STYLING (2 tests) ---

  describe('project badge styling', () => {

    // tc_project_badge_styling | Decisions: [TC-59, TC-56, XC-05, TC-51]
    it('Project badge has correct bg, color, padding, border-radius, and font-size', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
        getProjectById: vi.fn(() => makeProject({ id: 'p1', name: 'Alpha Project', category: 'research' })),
      });
      const badge = screen.getByTestId('task-card-project-badge-p1-t1');
      expect(badge).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
      expect(badge).toHaveStyle({ color: resolveToken('--text-secondary') });
      expect(badge).toHaveStyle({ padding: '2px 8px' });
      expect(badge).toHaveStyle({ borderRadius: '4px' });
      expect(badge).toHaveStyle({ fontSize: '11px' });
    });

    // tc_project_badge_max_width | Decisions: [TC-59]
    it('Project badge truncates long names with ellipsis at 150px max-width', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
        getProjectById: vi.fn(() => makeProject({ id: 'p1', name: 'Alpha Project', category: 'research' })),
      });
      const badge = screen.getByTestId('task-card-project-badge-p1-t1');
      expect(badge).toHaveStyle({ maxWidth: '150px' });
      expect(badge).toHaveStyle({ overflow: 'hidden' });
      expect(badge).toHaveStyle({ textOverflow: 'ellipsis' });
      expect(badge).toHaveStyle({ whiteSpace: 'nowrap' });
    });

  });

  // --- PROJECT BADGE EDGE CASES (1 test) ---

  describe('project badge edge cases', () => {

    // tc_project_badge_not_found | Decisions: [TC-59]
    it('Project badge does not render when getProjectById returns null', () => {
      const { mockContext } = renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0, percentComplete: 0, critical: false },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, {
        isSummary: vi.fn(() => false),
        getChildren: vi.fn(() => []),
        getProjectById: vi.fn(() => null),
      });
      expect(mockContext.getProjectById).toHaveBeenCalledWith('p1');
      const card = screen.getByTestId('task-card-p1-t1');
      expect(card).toBeInTheDocument();
      expect(card).toHaveTextContent('Write unit tests');
      expect(screen.queryByTestId('task-card-project-badge-p1-t1')).not.toBeInTheDocument();
    });

  });

  // --- SCHEDULED DATE RANGE ---
  // Dates are the contract's instants formatted in New York;
  // the card does no date arithmetic.

  describe('scheduled date range', () => {

    const project = () => makeProject({ id: 'p1', name: 'Alpha Project', category: 'research' });

    it('Date range shows start and finish formatted in New York', () => {
      renderTaskCard({
        task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0,
          start: '2026-11-16T20:00:00Z', finish: '2026-11-17T20:00:00Z' },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, { getProjectById: vi.fn(project) });
      const range = screen.getByTestId('task-card-date-range-p1-t1');
      expect(range.textContent).toBe('Nov 16 \u2013 Nov 17');
      expect(range).toHaveStyle({ color: resolveToken('--text-secondary') });
      expect(range).toHaveStyle({ whiteSpace: 'nowrap' });
    });

    it('An instant after midnight UTC but before midnight in New York shows the New York date', () => {
      renderTaskCard({
        task: { id: 'p1-t2', project: 'p1', title: 'Late work', status: 'not_started', type: 'code', hours: 2.0,
          start: '2026-11-16T22:00:00Z', finish: '2026-11-17T03:00:00Z' },
        isSelected: false, onClick: vi.fn(), depth: 0,
      }, { getProjectById: vi.fn(project) });
      expect(screen.getByTestId('task-card-date-range-p1-t2').textContent).toBe('Nov 16');
    });

    describe('edge cases', () => {

      it('A milestone (start equals finish) displays a single date without en-dash', () => {
        renderTaskCard({
          task: { id: 'p1-t3', project: 'p1', title: 'Release milestone', status: 'not_started', type: 'code', hours: 0, milestone: true,
            start: '2026-11-18T20:00:00Z', finish: '2026-11-18T20:00:00Z' },
          isSelected: false, onClick: vi.fn(), depth: 0,
        }, { getProjectById: vi.fn(project) });
        expect(screen.getByTestId('task-card-date-range-p1-t3').textContent).toBe('Nov 18');
        expect(screen.queryByText('\u2013')).not.toBeInTheDocument();
      });

      it('A cancelled task has no dates and shows no date range', () => {
        renderTaskCard({
          task: { id: 'p1-t4', project: 'p1', title: 'Dropped', status: 'cancelled', type: 'code', hours: 6.0,
            start: null, finish: null, lateFinish: null },
          isSelected: false, onClick: vi.fn(), depth: 0,
        }, { getProjectById: vi.fn(project) });
        expect(screen.queryByTestId('task-card-date-range-p1-t4')).not.toBeInTheDocument();
      });

      it('The date range does not depend on the project: it renders without project context', () => {
        renderTaskCard({
          task: { id: 'p1-t1', project: 'p1', title: 'Write unit tests', status: 'in_progress', type: 'code', hours: 8.0,
            start: '2026-11-16T14:00:00Z', finish: '2026-11-16T22:00:00Z' },
          isSelected: false, onClick: vi.fn(), depth: 0,
        }, { getProjectById: vi.fn(() => null) });
        expect(screen.getByTestId('task-card-date-range-p1-t1').textContent).toBe('Nov 16');
      });

    });

  });

});
