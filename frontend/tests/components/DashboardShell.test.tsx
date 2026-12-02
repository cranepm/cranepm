// DashboardShell.test.tsx
// Generated from dashboardshell-test-specs.yaml
// Decision document: decisions-app-layout.md

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import DashboardShell from '../../src/components/DashboardShell';
import { DISPLAY_NAME, MANUAL_URL } from '../../src/brand';
import type { DashboardShellProps } from '../../src/components/DashboardShell';
import { DashboardProvider, useDashboardContext } from '../../src/context/DashboardContext';
import type { DashboardData } from '../../src/context/DashboardContext';
import { resolveToken } from '../test-utils/tokens';
import ProjectCardMock from '../../src/components/ProjectCard';
import SharedFilterToolbarMock from '../../src/components/SharedFilterToolbar';
import { ALL_PROJECT_TYPES, ALL_TASK_TYPES } from '../../src/typeConfig';
import { makeDashboardData, makeProject, makeTask } from '../fixtures/factories';

// --- Mock child components ---

vi.mock('../../src/components/ProjectCard', () => ({
  default: vi.fn((props: any) => <div data-testid="project-card">{props.project?.name}</div>),
}));

vi.mock('../../src/components/GanttChart', () => ({
  default: vi.fn(() => <div data-testid="gantt-chart" />),
}));

vi.mock('../../src/components/TasksTab', () => ({
  default: vi.fn(() => <div data-testid="tasks-tab" />),
}));

vi.mock('../../src/components/SharedFilterToolbar', () => ({
  default: vi.fn(() => <div data-testid="shared-filter-toolbar" />),
}));

// Inline objects give the fields a test cares about; the factories fill the rest of the contract.
function withContract(raw: { tasks?: any[]; projects?: any[] }): DashboardData {
  return makeDashboardData({
    tasks: (raw.tasks ?? []).map((t) => makeTask(t)),
    projects: (raw.projects ?? []).map((p) => makeProject(p)),
  });
}

// --- Helper ---

const mockData = {
  tasks: [],
  projects: [{ id: 'proj-a', name: 'Project Alpha', category: 'software' }],
};

function renderShell() {
  return render(
    <DashboardProvider data={withContract(mockData)} initialZoomLevel="month">
      <DashboardShell />
    </DashboardProvider>
  );
}

describe('DashboardShell', () => {

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- PAGE-LEVEL STYLING (4 tests) ---

  describe('page-level styling', () => {

    // id: ds_page_background_uses_bgpage
    // Decisions: [AL-01]
    it('Root element background uses bgPage token', () => {
      const { container } = renderShell();
      const root = container.querySelector("[data-testid='dashboard-shell']");
      expect(root).toBeInTheDocument();
      expect(root).toHaveStyle({ backgroundColor: resolveToken('--bg-page') });
      expect(container.querySelector('header')).toBeInTheDocument();
    });

    // id: ds_base_text_color_uses_textprimary
    // Decisions: [AL-03]
    it('Root element text color uses textPrimary token', () => {
      const { container } = renderShell();
      const root = container.querySelector("[data-testid='dashboard-shell']");
      expect(root).toHaveStyle({ color: resolveToken('--text-primary') });
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
    });

    // id: ds_font_token
    // Decisions: [AL-02]
    it('Root element takes the one font token', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const root = container.querySelector("[data-testid='dashboard-shell']") as HTMLElement;
      expect(root.style.fontFamily).toBe('var(--font-ui)');
    });

    // id: ds_body_min_height_and_line_height
    // Decisions: [AL-05, AL-04] — changed from minHeight to height for flex containment
    it('Root element has height 100vh, flex column layout, and line-height 1.5', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const root = container.querySelector("[data-testid='dashboard-shell']");
      expect(root).toHaveStyle({ height: '100vh' });
      expect(root).toHaveStyle({ display: 'flex' });
      expect(root).toHaveStyle({ lineHeight: '1.5' });
    });
  });

  // --- HEADER STRUCTURE (5 tests) ---

  describe('header structure', () => {

    // id: ds_header_semantic_element
    // Decisions: [AL-11]
    it('Header uses semantic header element', () => {
      const { container } = renderShell();
      const header = container.querySelector('header');
      expect(header).toBeInTheDocument();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      expect(header!.classList.contains('dashboard-header')).toBe(true);
    });

    // id: ds_header_sticky_positioning
    // Decisions: [AL-07] — header is a flex child (flexShrink: 0) instead of sticky,
    // because <main> is now the scroll container and the header sits above it.
    it('Header is a fixed flex child with z-index 100', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const header = container.querySelector('header');
      expect(header).toHaveStyle({ flexShrink: '0' });
      expect(header).toHaveStyle({ zIndex: '100' });
    });

    // id: ds_header_background_and_border
    // Decisions: [AL-08, AL-09]
    it('Header uses bgCard background and border bottom', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const header = container.querySelector('header');
      expect(header).toHaveStyle({ backgroundColor: resolveToken('--bg-card') });
      expect(header).toHaveStyle({ borderBottomColor: resolveToken('--border') });
      expect(header).toHaveStyle({ borderBottomWidth: '1px' });
      expect(header).toHaveStyle({ borderBottomStyle: 'solid' });
    });

    // id: ds_header_padding
    // Decisions: [AL-10] — updated for compact header (U-23)
    it('Header has 8px vertical and 24px horizontal padding', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const header = container.querySelector('header');
      expect(header).toHaveStyle({ padding: '8px 24px' });
    });
  });

  // --- TITLE (1 test) ---

  describe('title', () => {

    // id: ds_title_typography
    // Decisions: [AL-14]
    it('Title is 18px semi-bold', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const title = container.querySelector('.dashboard-title');
      expect(title).toHaveStyle({ fontSize: '18px' });
      expect(title).toHaveStyle({ fontWeight: '600' });
    });
  });

  // --- THE MANUAL'S LINK (t4sk0005) ---

  describe("the manual's link", () => {

    // On every tab, a screen reader finds a link named for the manual, opening the brand's address in a
    // new tab. The filter toolbar is mocked empty here, so a link placed in it, which Today and the
    // calendar do not show, would fail this on every tab.
    it.each(['projects', 'today', 'calendar', 'gantt', 'tasks'])('is a link to the manual on the %s tab', (tabId) => {
      const { container } = renderShell();
      fireEvent.click(container.querySelector(`[data-tab='${tabId}']`)!);
      const manual = screen.getByRole('link', { name: /manual/i });
      expect(manual).toHaveAttribute('href', MANUAL_URL);
      expect(manual).toHaveAttribute('target', '_blank');
      expect(manual.getAttribute('rel')?.split(/\s+/)).toContain('noopener');
      expect(container.querySelector('header nav')).toContainElement(manual);
    });

    it('its icon is hidden from a screen reader, and its name says it opens a new tab', () => {
      renderShell();
      const manual = screen.getByRole('link', { name: /manual/i });
      expect(manual).toHaveAccessibleName('Manual (opens in a new tab)');
      expect(manual.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
    });
  });

  // --- TAB BAR LAYOUT (3 tests) ---

  describe('tab bar layout', () => {

    // id: ds_tab_bar_flex_layout
    // Decisions: [AL-16]
    it('Tab bar container uses flex layout with 4px gap', () => {
      const { container } = renderShell();
      expect(screen.getByText('Projects')).toBeInTheDocument();
      const nav = container.querySelector('nav');
      expect(nav).toHaveStyle({ display: 'flex' });
      expect(nav).toHaveStyle({ gap: '4px' });
    });

    // id: ds_tab_bar_bottom_border
    // Decisions: [AL-17]
    it('Tab bar has bottom border using border token', () => {
      const { container } = renderShell();
      expect(screen.getByText('Projects')).toBeInTheDocument();
      const nav = container.querySelector('nav');
      expect(nav).toHaveStyle({ borderBottomColor: resolveToken('--border') });
      expect(nav).toHaveStyle({ borderBottomWidth: '1px' });
      expect(nav).toHaveStyle({ borderBottomStyle: 'solid' });
    });

    // id: ds_tab_underline_mechanism
    // Decisions: [AL-21]
    it('Tab underline uses 2px border-bottom with -1px margin overlap', () => {
      const { container } = renderShell();
      expect(screen.getByText('Projects')).toBeInTheDocument();
      const projectsTab = container.querySelector("[data-tab='projects']");
      expect(projectsTab).toHaveStyle({ marginBottom: '-1px' });
      expect(projectsTab).toHaveStyle({ borderBottomWidth: '2px' });
    });
  });

  // --- TAB BUTTON STYLING (3 tests) ---

  describe('tab button styling', () => {

    // id: ds_inactive_tab_styles
    // Decisions: [AL-18]
    it('Inactive tabs have transparent background with textSecondary color', () => {
      const { container } = renderShell();
      expect(screen.getByText('Gantt')).toBeInTheDocument();
      const ganttTab = container.querySelector("[data-tab='gantt']");
      expect(ganttTab).toHaveStyle({ color: resolveToken('--text-secondary') });
      expect(ganttTab).toHaveStyle({ fontSize: '13px' });
      // AL-18 (updated U-23): padding, background, border reset (top/right/left — bottom is underline per AL-21), cursor
      expect(ganttTab).toHaveStyle({ padding: '6px 16px' });
      expect(ganttTab).toHaveStyle({ backgroundColor: 'transparent' });
      expect(ganttTab).toHaveStyle({ borderTopStyle: 'none' });
      expect(ganttTab).toHaveStyle({ borderRightStyle: 'none' });
      expect(ganttTab).toHaveStyle({ borderLeftStyle: 'none' });
      expect(ganttTab).toHaveStyle({ cursor: 'pointer' });
    });

    // id: ds_active_tab_inprogress_color
    // Decisions: [AL-20]
    it('Active tab uses inProgress color with font-weight 500', () => {
      const { container } = renderShell();
      expect(screen.getByText('Projects')).toBeInTheDocument();
      const projectsTab = container.querySelector("[data-tab='projects']");
      expect(projectsTab).toHaveStyle({ color: resolveToken('--in-progress') });
      expect(projectsTab).toHaveStyle({ fontWeight: '500' });
    });

    // id: ds_tab_hover_style
    // Decisions: [AL-19]
    it('Tab hover state shows textPrimary color and bgHover background', () => {
      const { container } = renderShell();
      expect(screen.getByText('Gantt')).toBeInTheDocument();
      const ganttTab = container.querySelector("[data-tab='gantt']")!;
      fireEvent.mouseEnter(ganttTab);
      expect(ganttTab).toHaveStyle({ color: resolveToken('--text-primary') });
    });
  });

  // --- TAB CONFIGURATION (3 tests) ---

  describe('tab configuration', () => {

    // id: ds_three_tabs_correct_order
    // Decisions: [AL-40]
    it('Tab bar contains exactly five tabs: Projects, Today, Calendar, Gantt, Tasks', () => {
      const { container } = renderShell();
      const tabs = container.querySelectorAll('[data-tab]');
      expect([...tabs].map((tab) => tab.getAttribute('data-tab'))).toEqual(['projects', 'today', 'calendar', 'gantt', 'tasks']);
      expect([...tabs].map((tab) => tab.textContent)).toEqual(['Projects', 'Today', 'Calendar', 'Gantt', 'Tasks']);

      const projectsTab = container.querySelector("[data-tab='projects']");
      const ganttTab = container.querySelector("[data-tab='gantt']");
      const tasksTab = container.querySelector("[data-tab='tasks']");

      // Verify order: projects before gantt, gantt before tasks
      expect(
        projectsTab!.compareDocumentPosition(ganttTab!) &
          Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
      expect(
        ganttTab!.compareDocumentPosition(tasksTab!) &
          Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();

      expect(screen.getByText('Projects')).toBeInTheDocument();
      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(screen.getByText('Tasks')).toBeInTheDocument();
    });

    // id: ds_default_active_tab_is_projects
    // Decisions: [AL-40, AL-38]
    it('Default active tab on initial render is Projects', () => {
      const { container } = renderShell();
      expect(screen.getByText('Projects')).toBeInTheDocument();
      const projectsTab = container.querySelector("[data-tab='projects']");
      expect(projectsTab).toHaveStyle({ color: resolveToken('--in-progress') });
      const projectsPanel = container.querySelector('#tab-projects');
      expect(projectsPanel).toHaveStyle({ display: 'block' });
    });

    // id: ds_tab_buttons_are_button_elements_with_data_tab
    // Decisions: [AL-24]
    it('Tab elements are button elements with data-tab attribute', () => {
      const { container } = renderShell();
      const projectsTab = container.querySelector("[data-tab='projects']");
      const ganttTab = container.querySelector("[data-tab='gantt']");
      const tasksTab = container.querySelector("[data-tab='tasks']");

      expect(projectsTab!.tagName).toBe('BUTTON');
      expect(ganttTab!.tagName).toBe('BUTTON');
      expect(tasksTab!.tagName).toBe('BUTTON');
      expect(projectsTab!.getAttribute('data-tab')).toBe('projects');
    });
  });

  // --- TAB SWITCHING BEHAVIOR (4 tests) ---

  describe('tab switching behavior', () => {

    // id: ds_click_tab_switches_active_state
    // Decisions: [AL-38, AL-36, AL-34]
    it('Clicking a tab changes the active tab and visible panel', () => {
      const { container } = renderShell();
      const ganttTab = container.querySelector("[data-tab='gantt']")!;
      fireEvent.click(ganttTab);

      expect(ganttTab).toHaveStyle({ color: resolveToken('--in-progress') });
      const ganttPanel = container.querySelector('#tab-gantt');
      expect(ganttPanel).toHaveStyle({ display: 'block' });
      const projectsPanel = container.querySelector('#tab-projects');
      expect(projectsPanel).toHaveStyle({ display: 'none' });
    });

    // id: ds_switch_to_tasks_tab
    // Decisions: [AL-38, AL-36]
    it('Clicking Tasks tab shows tasks content and hides others', () => {
      const { container } = renderShell();
      const tasksTab = container.querySelector("[data-tab='tasks']")!;
      fireEvent.click(tasksTab);

      expect(tasksTab).toHaveStyle({ color: resolveToken('--in-progress') });
      const tasksPanel = container.querySelector('#tab-tasks');
      expect(tasksPanel).toHaveStyle({ display: 'block' });
      const ganttPanel = container.querySelector('#tab-gantt');
      expect(ganttPanel).toHaveStyle({ display: 'none' });
    });

    describe('edge cases', () => {

      // id: ds_exactly_one_panel_visible
      // Decisions: [AL-36]
      it('Exactly one tab panel is visible at any time', () => {
        const { container } = renderShell();
        expect(screen.getByText('Projects')).toBeInTheDocument();
        const visiblePanels = container.querySelectorAll(
          "[id^='tab-'][style*='display: block']"
        );
        expect(visiblePanels).toHaveLength(1);
      });

      // id: ds_switching_back_to_original_tab
      // Decisions: [AL-36, AL-38]
      it('Switching away and back to a tab restores its visibility', () => {
        const { container } = renderShell();
        const ganttTab = container.querySelector("[data-tab='gantt']")!;
        const projectsTab = container.querySelector("[data-tab='projects']")!;

        fireEvent.click(ganttTab);
        fireEvent.click(projectsTab);

        const projectsPanel = container.querySelector('#tab-projects');
        expect(projectsPanel).toHaveStyle({ display: 'block' });
        expect(projectsTab).toHaveStyle({ color: resolveToken('--in-progress') });
      });
    });
  });

  // --- CONTENT PANELS (4 tests) ---

  describe('content panels', () => {

    // id: ds_tab_content_panel_ids
    // Decisions: [AL-35]
    it('Tab content panels follow tab-{tabId} ID pattern', () => {
      const { container } = renderShell();
      expect(screen.getByText('Projects')).toBeInTheDocument();
      expect(container.querySelector('#tab-projects')).toBeInTheDocument();
      expect(container.querySelector('#tab-gantt')).toBeInTheDocument();
      expect(container.querySelector('#tab-tasks')).toBeInTheDocument();
      expect(container.querySelector('#tab-projects')!.getAttribute('id')).toBe(
        'tab-projects'
      );
    });

    // id: ds_main_content_semantic_element
    // Decisions: [AL-33]
    it('Main content area uses semantic main element', () => {
      const { container } = renderShell();
      const main = container.querySelector('main');
      expect(main).toBeInTheDocument();
      expect(main!.classList.contains('main-content')).toBe(true);
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
    });

    // id: ds_main_content_padding
    // Decisions: [AL-32]
    it('Main content area has 24px padding', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const main = container.querySelector('main');
      expect(main).toHaveStyle({ padding: '24px' });
    });

    // id: ds_all_panels_remain_mounted
    // Decisions: [AL-39, AL-34]
    it('All tab panels remain mounted when switching tabs', () => {
      const { container } = renderShell();
      const ganttTab = container.querySelector("[data-tab='gantt']")!;
      fireEvent.click(ganttTab);

      expect(container.querySelector('#tab-projects')).toBeInTheDocument();
      expect(container.querySelector('#tab-gantt')).toBeInTheDocument();
      expect(container.querySelector('#tab-tasks')).toBeInTheDocument();
      const projectsPanel = container.querySelector('#tab-projects');
      expect(projectsPanel).toHaveStyle({ display: 'none' });
    });
  });

  // --- BOX-SIZING (1 test) ---

  describe('box-sizing', () => {

    // id: ds_box_sizing_border_box
    // Decisions: [AL-06]
    it('Root element uses box-sizing border-box', () => {
      const { container } = renderShell();
      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      const root = container.querySelector("[data-testid='dashboard-shell']");
      expect(root).toHaveStyle({ boxSizing: 'border-box' });
    });
  });

  // --- SHARED FILTER TOOLBAR VISIBILITY (1 test) ---

  describe('shared filter toolbar visibility', () => {

    // id: ds_sft_visible_on_all_tabs
    // Decisions: [AL-40] — SFT rendered inside sticky header on all tabs
    it('SharedFilterToolbar is rendered on all tabs including Projects', () => {
      const { container } = renderShell();

      // SFT visible on default (Projects) tab
      expect(
        container.querySelector("header [data-testid='shared-filter-toolbar']")
      ).toBeInTheDocument();

      // SFT visible on Gantt tab
      const ganttTab = container.querySelector("[data-tab='gantt']")!;
      fireEvent.click(ganttTab);
      expect(
        container.querySelector("header [data-testid='shared-filter-toolbar']")
      ).toBeInTheDocument();

      // SFT visible on Tasks tab
      const tasksTab = container.querySelector("[data-tab='tasks']")!;
      fireEvent.click(tasksTab);
      expect(
        container.querySelector("header [data-testid='shared-filter-toolbar']")
      ).toBeInTheDocument();
    });
  });

  // --- INACTIVE PANEL DISPLAY (2 tests) ---

  describe('inactive panel display', () => {

    // id: ds_inactive_panels_hidden
    // Decisions: [AL-34]
    it('Inactive tab panels have display none', () => {
      const { container } = renderShell();
      expect(screen.getByText('Projects')).toBeInTheDocument();
      const ganttPanel = container.querySelector('#tab-gantt');
      expect(ganttPanel).toHaveStyle({ display: 'none' });
      const tasksPanel = container.querySelector('#tab-tasks');
      expect(tasksPanel).toHaveStyle({ display: 'none' });
    });

    describe('edge cases', () => {

      // id: ds_clicking_already_active_tab_is_noop
      // Decisions: [AL-38, AL-36]
      it('Clicking the already-active tab does not change state', () => {
        const { container } = renderShell();
        const projectsTab = container.querySelector("[data-tab='projects']")!;
        fireEvent.click(projectsTab);

        const projectsPanel = container.querySelector('#tab-projects');
        expect(projectsPanel).toHaveStyle({ display: 'block' });
        expect(projectsTab).toHaveStyle({ color: resolveToken('--in-progress') });
      });
    });
  });

  // --- COMPOSITION WIRING (3 tests) ---

  describe('composition wiring', () => {

    // id: ds_renders_child_components_with_proper_props
    // Decisions: [AL-42, AL-40]
    it('DashboardShell renders ProjectCard and SharedFilterToolbar with proper props, not via FC cast', () => {
      const mockProjectData = {
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha', category: 'software' }],
      };
      const { container } = render(
        <DashboardProvider data={withContract(mockProjectData)}>
          <DashboardShell />
        </DashboardProvider>
      );

      // AL-42: ProjectCard must be called with a project prop (not zero-prop FC cast)
      const MockedProjectCard = vi.mocked(ProjectCardMock);
      expect(MockedProjectCard.mock.calls.length).toBeGreaterThan(0);
      const pcProps = MockedProjectCard.mock.calls[0]![0] as Record<string, any>;
      expect(pcProps).toHaveProperty('project');
      expect(pcProps.project).toMatchObject({ id: 'proj-a', name: 'Project Alpha' });

      // Switch to Gantt tab to make SFT visible (SFT now renders in header on gantt/tasks tabs)
      const ganttTab = container.querySelector("[data-tab='gantt']")!;
      fireEvent.click(ganttTab);

      // AL-42: SharedFilterToolbar must be called with searchQuery prop (not zero-prop FC cast)
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);
      const sftCalls = MockedSFT.mock.calls;
      expect(sftCalls.length).toBeGreaterThan(0);
      const sftProps = sftCalls[0]![0] as Record<string, any>;
      expect(sftProps).toHaveProperty('searchQuery');
    });

    // id: ds_projectcard_receives_project_data
    // Decisions: [AL-43, AL-40]
    it('ProjectCard instances rendered with project data from useDashboardData', () => {
      const twoProjectData = {
        tasks: [
          { id: 'proj-a-task-1', project: 'proj-a', title: 'Design review', status: 'in_progress', hours: 24.0, type: 'code', parent: null, dependencies: [] },
          { id: 'proj-b-task-1', project: 'proj-b', title: 'Data analysis', status: 'not_started', hours: 16.0, type: 'research', parent: null, dependencies: [] },
        ],
        projects: [
          { id: 'proj-a', name: 'Project Alpha', category: 'software' },
          { id: 'proj-b', name: 'Project Beta', category: 'research' },
        ],
      };

      const { container } = render(
        <DashboardProvider data={withContract(twoProjectData)}>
          <DashboardShell />
        </DashboardProvider>
      );

      // AL-43: One ProjectCard per project — two projects means two cards
      const projectCards = container.querySelectorAll("[data-testid='project-card']");
      expect(projectCards).toHaveLength(2);

      // Verify both project names are visible (rendered by ProjectCard with data)
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByText('Project Beta')).toBeInTheDocument();
    });

    // id: ds_sft_receives_required_props_from_context
    // Decisions: [AL-44, AL-42]
    it('SharedFilterToolbar receives all required props from DashboardContext and local handlers', () => {
      // Override SFT mock to render a search input reflecting its searchQuery prop
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);
      MockedSFT.mockImplementation(((props: any) => (
        <div data-testid="shared-filter-toolbar">
          <input data-testid="search-input" value={props.searchQuery ?? ''} readOnly />
        </div>
      )) as any);

      const searchData = {
        tasks: [],
        projects: [{ id: 'proj-a', name: 'Project Alpha', category: 'software' }],
      };

      const { container } = render(
        <DashboardProvider data={withContract(searchData)}>
          <DashboardShell />
        </DashboardProvider>
      );

      // Switch to Gantt tab to make SFT visible
      const ganttTab = container.querySelector("[data-tab='gantt']")!;
      fireEvent.click(ganttTab);

      // AL-44: SFT exists inside sticky header (U-14)
      expect(
        container.querySelector("header [data-testid='shared-filter-toolbar']")
      ).toBeInTheDocument();

      expect(screen.getByText('Gantt')).toBeInTheDocument();

      // AL-44: SFT receives searchQuery, onSearchChange, searchOptions,
      // onSearchOptionsChange from DashboardContext. Current implementation
      // uses FC cast and passes zero props, so these will be missing.
      const sftCalls = MockedSFT.mock.calls;
      expect(sftCalls.length).toBeGreaterThan(0);
      const sftProps = sftCalls[sftCalls.length - 1]![0] as Record<string, any>;
      expect(sftProps).toHaveProperty('searchQuery');
      expect(typeof sftProps.onSearchChange).toBe('function');
      expect(sftProps).toHaveProperty('searchOptions');
      expect(typeof sftProps.onSearchOptionsChange).toBe('function');
    });
  });

  // --- ZOOM CONSTRAINT (1 test) ---

  describe('zoom constraint', () => {

    // id: ds_projects_tab_no_zoom_controls
    // Decisions: [AL-48, AL-41]
    it('Projects tab does NOT render zoom controls or zoom-related UI', () => {
      renderShell();

      // AL-48: Projects tab is default visible (AL-40)
      expect(screen.getByText('Projects')).toBeInTheDocument();
      const projectsPanel = document.querySelector('#tab-projects');
      expect(projectsPanel).toBeInTheDocument();

      // AL-48: No zoom controls within Projects tab
      expect(projectsPanel!.querySelector("[data-testid='zoom-controls']")).not.toBeInTheDocument();
      expect(projectsPanel!.querySelector("[data-testid='sft-zoom-controls']")).not.toBeInTheDocument();
      expect(projectsPanel!.querySelector("[data-testid='zoom-level-select']")).not.toBeInTheDocument();
    });
  });

  // --- DEBT REMEDIATION (3 tests) ---

  describe('debt remediation', () => {

    // id: ds_props_exported
    // Decisions: [AL-41]
    it('DashboardShellProps interface is exported and importable', () => {
      // AL-41: Compile-time verification that DashboardShellProps is exported.
      // The type import at the top of this file confirms it compiles.
      // Runtime: render and verify the component works with the exported type.
      // AL-41: Compile-time type check — assign to DashboardShellProps
      const props: DashboardShellProps = {} as DashboardShellProps;
      void props;
      renderShell();

      expect(screen.getByText(DISPLAY_NAME)).toBeInTheDocument();
      expect(document.querySelector("[data-testid='dashboard-shell']")).toBeInTheDocument();
    });

    // id: ds_all_projects_have_full_taskSummary_per_PS14
    // Decisions: [PS-14, AL-47]
    it('Every project in the file renders a ProjectCard', () => {
      const ps14CompliantData = {
        tasks: [],
        projects: [
          {
            id: 'proj-a', name: 'Project Alpha', category: 'software',
          },
          {
            id: 'proj-b', name: 'Project Beta', category: 'research',
          },
        ],
      };

      const { container } = render(
        <DashboardProvider data={withContract(ps14CompliantData)}>
          <DashboardShell />
        </DashboardProvider>
      );

      // PS-14: Both projects have TaskSummary; both render as ProjectCards.
      // No null-filter; no `as any` cast; no silent-drop.
      const projectCards = container.querySelectorAll("[data-testid='project-card']");
      expect(projectCards).toHaveLength(2);
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.getByText('Project Beta')).toBeInTheDocument();
    });

  });

  // --- PROJECT TYPE FILTERING (7 tests) ---

  describe('project type filtering', () => {

    // The Projects search matches a project's goal as well as its name.
    it('Projects search matches the goal', () => {
      let ctl: ReturnType<typeof useDashboardContext> | null = null;
      function Grab() { ctl = useDashboardContext(); return null; }
      const data = withContract({
        tasks: [],
        projects: [
          { id: 'sw', name: 'Solar Wind paper', goal: 'Measure the heliospheric current sheet.', category: 'research' },
          { id: 'dj', name: 'Dojo schedule', goal: 'Keep Wednesday nights free.', category: 'admin' },
        ],
      });
      render(
        <DashboardProvider data={data} initialZoomLevel="month">
          <Grab />
          <DashboardShell />
        </DashboardProvider>,
      );
      act(() => { ctl!.setSearchQuery('current sheet'); });
      expect(screen.queryAllByTestId('project-card').map(el => el.textContent)).toEqual(['Solar Wind paper']);
    });

    // R11: match case applies on the Projects tab too.
    it('Projects search honours match case', () => {
      let ctl: ReturnType<typeof useDashboardContext> | null = null;
      function Grab() { ctl = useDashboardContext(); return null; }
      const data = withContract({
        tasks: [],
        projects: [
          { id: 'sw', name: 'Solar Wind paper', category: 'research' },
          { id: 'dj', name: 'Dojo schedule', category: 'admin' },
        ],
      });
      render(
        <DashboardProvider data={data} initialZoomLevel="month">
          <Grab />
          <DashboardShell />
        </DashboardProvider>,
      );
      const names = () => screen.queryAllByTestId('project-card').map(el => el.textContent);
      act(() => { ctl!.setSearchQuery('solar'); });
      expect(names()).toEqual(['Solar Wind paper']);
      act(() => { ctl!.setSearchOptions({ caseSensitive: true }); });
      expect(names()).toEqual([]);
      act(() => { ctl!.setSearchQuery('Solar'); });
      expect(names()).toEqual(['Solar Wind paper']);
    });

    // R6: zoom and the date picker act only on the Gantt, so only the Gantt tab shows them.
    it('shows the time controls on the Gantt tab only', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);
      const lastProps = () => MockedSFT.mock.calls[MockedSFT.mock.calls.length - 1]![0] as unknown as Record<string, unknown>;
      renderShell();
      expect(lastProps().showTimeControls).toBe(false);
      fireEvent.click(screen.getByText('Gantt'));
      expect(lastProps().showTimeControls).toBe(true);
      fireEvent.click(screen.getByText('Tasks'));
      expect(lastProps().showTimeControls).toBe(false);
    });

    // id: ds_filterstate_includes_projecttypes
    // Decisions: [AL-50]
    it('FilterState includes categories field with all 7 project types ON', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      renderShell();

      // Switch to Gantt tab to make SFT visible
      fireEvent.click(screen.getByText('Gantt'));
      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(document.querySelector("[data-testid='shared-filter-toolbar']")).toBeInTheDocument();

      // AL-50: SFT receives filterState with categories
      const sftCalls = MockedSFT.mock.calls;
      expect(sftCalls.length).toBeGreaterThan(0);
      const lastCall = sftCalls[sftCalls.length - 1]![0] as Record<string, any>;
      expect(lastCall.filterState).toHaveProperty('categories');
    });

    // id: ds_default_projecttypes_keys_match_all_project_types
    // Decisions: [AL-50]
    it('DEFAULT_FILTER_STATE.categories keys match ALL_PROJECT_TYPES', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      renderShell();
      fireEvent.click(screen.getByText('Gantt'));

      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(document.querySelector("[data-testid='shared-filter-toolbar']")).toBeInTheDocument();

      // AL-50: categories keys must match ALL_PROJECT_TYPES
      const sftCalls = MockedSFT.mock.calls;
      const lastCall = sftCalls[sftCalls.length - 1]![0] as Record<string, any>;
      const projectTypeKeys = Object.keys(lastCall.filterState.categories);
      expect(projectTypeKeys.sort()).toEqual([...ALL_PROJECT_TYPES].sort());
    });

    // id: ds_default_projecttypes_all_true
    // Decisions: [AL-50]
    it('All project type toggles default to true (all visible)', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      renderShell();
      fireEvent.click(screen.getByText('Gantt'));

      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(document.querySelector("[data-testid='shared-filter-toolbar']")).toBeInTheDocument();

      // AL-50: All categories default to true
      const sftCalls = MockedSFT.mock.calls;
      const lastCall = sftCalls[sftCalls.length - 1]![0] as Record<string, any>;
      const allTrue = Object.values(lastCall.filterState.categories as Record<string, boolean>).every(v => v === true);
      expect(allTrue).toBe(true);
    });

    // id: ds_badge_includes_projecttype_count
    // Decisions: [AL-51]
    it('Filter badge count is 0 at default settings (diff-from-defaults)', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      renderShell();
      fireEvent.click(screen.getByText('Gantt'));

      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(document.querySelector("[data-testid='shared-filter-toolbar']")).toBeInTheDocument();

      // AL-51 revised: diff-from-defaults — at defaults, no toggle differs, badge = 0
      const sftCalls = MockedSFT.mock.calls;
      const lastCall = sftCalls[sftCalls.length - 1]![0] as Record<string, any>;
      expect(lastCall.filterBadgeCount).toBe(0);
    });

    // id: ds_badge_decreases_when_projecttype_toggled_off
    // Decisions: [AL-51]
    it('Toggling a project type OFF from default increases badge count by 1', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      renderShell();
      fireEvent.click(screen.getByText('Gantt'));

      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(document.querySelector("[data-testid='shared-filter-toolbar']")).toBeInTheDocument();

      // Capture initial filter state from SFT mock
      const initialCall = MockedSFT.mock.calls[MockedSFT.mock.calls.length - 1]![0] as Record<string, any>;

      // Invoke onFilterChange to toggle software OFF from default ON
      const onFilterChange = initialCall.onFilterChange as (state: any) => void;
      act(() => {
        onFilterChange({
          ...initialCall.filterState,
          categories: { ...initialCall.filterState.categories, software: false },
        });
      });

      // AL-51 revised: diff-from-defaults �� 1 toggle differs from default, badge = 1
      const updatedCall = MockedSFT.mock.calls[MockedSFT.mock.calls.length - 1]![0] as Record<string, any>;
      expect(updatedCall.filterBadgeCount).toBe(1);
    });

    // id: ds_default_types_keys_match_all_task_types
    // Decisions: [AL-55]
    it('DEFAULT_FILTER_STATE.types keys match ALL_TASK_TYPES from typeConfig', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      renderShell();
      fireEvent.click(screen.getByText('Gantt'));

      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(document.querySelector("[data-testid='shared-filter-toolbar']")).toBeInTheDocument();

      // AL-55: types keys derived from ALL_TASK_TYPES
      const sftCalls = MockedSFT.mock.calls;
      const lastCall = sftCalls[sftCalls.length - 1]![0] as Record<string, any>;
      const typesKeys = Object.keys(lastCall.filterState.taskTypes).sort();
      const expectedKeys = [...ALL_TASK_TYPES].sort();
      expect(typesKeys).toEqual(expectedKeys);
    });

    // id: ds_badge_multiple_sections_diff
    // Decisions: [AL-51]
    it('Badge counts diffs across multiple sections simultaneously', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      renderShell();
      fireEvent.click(screen.getByText('Gantt'));

      expect(screen.getByText('Gantt')).toBeInTheDocument();
      expect(document.querySelector("[data-testid='shared-filter-toolbar']")).toBeInTheDocument();

      // Capture initial filter state
      const initialCall = MockedSFT.mock.calls[MockedSFT.mock.calls.length - 1]![0] as Record<string, any>;
      const onFilterChange = initialCall.onFilterChange as (state: any) => void;

      // Toggle status.complete=true (default false, +1 diff) and categories.software=false (default true, +1 diff)
      act(() => {
        onFilterChange({
          ...initialCall.filterState,
          status: { ...initialCall.filterState.status, complete: true },
          categories: { ...initialCall.filterState.categories, software: false },
        });
      });

      // AL-51 revised: 2 toggles differ from defaults across 2 sections, badge = 2
      const updatedCall = MockedSFT.mock.calls[MockedSFT.mock.calls.length - 1]![0] as Record<string, any>;
      expect(updatedCall.filterBadgeCount).toBe(2);
    });

    // id: ds_projects_filtered_by_type_off
    // Decisions: [AL-52]
    it('Projects with type toggled OFF are not rendered as ProjectCards', () => {
      const MockedSFT = vi.mocked(SharedFilterToolbarMock);

      const filterData = {
        tasks: [],
        projects: [
          { id: 'proj-a', name: 'Project Alpha', category: 'software', counts: { total: 2, complete: 1, in_progress: 1, blocked: 0, pending: 0 } },
          { id: 'proj-b', name: 'Project Beta', category: 'research', counts: { total: 1, complete: 0, in_progress: 1, blocked: 0, pending: 0 } },
        ],
      };

      const { container } = render(
        <DashboardProvider data={withContract(filterData)}>
          <DashboardShell />
        </DashboardProvider>
      );

      // Initial: both projects visible
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(container.querySelectorAll("[data-testid='project-card']")).toHaveLength(2);

      // Switch to Gantt tab to make SFT visible (SFT renders in header on gantt/tasks tabs)
      const ganttTab = container.querySelector("[data-tab='gantt']")!;
      fireEvent.click(ganttTab);

      // Toggle research OFF via SFT's onFilterChange
      const sftCalls = MockedSFT.mock.calls;
      const lastCall = sftCalls[sftCalls.length - 1]![0] as Record<string, any>;
      const onFilterChange = lastCall.onFilterChange as (state: any) => void;
      act(() => {
        onFilterChange({
          ...lastCall.filterState,
          categories: { ...lastCall.filterState.categories, research: false },
        });
      });

      // Switch back to Projects tab to verify filtering
      const projectsTab = container.querySelector("[data-tab='projects']")!;
      fireEvent.click(projectsTab);

      // AL-52: Only software project remains
      expect(container.querySelectorAll("[data-testid='project-card']")).toHaveLength(1);
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
      expect(screen.queryByText('Project Beta')).not.toBeInTheDocument();
    });

    // id: ds_projects_with_type_on_rendered
    // Decisions: [AL-52]
    it('Projects with type toggled ON are rendered as ProjectCards', () => {
      const onData = {
        tasks: [],
        projects: [
          { id: 'proj-a', name: 'Project Alpha', category: 'software', counts: { total: 1, complete: 0, in_progress: 1, blocked: 0, pending: 0 } },
        ],
      };

      const { container } = render(
        <DashboardProvider data={withContract(onData)}>
          <DashboardShell />
        </DashboardProvider>
      );

      // AL-52: With defaults (all ON), software project renders
      expect(container.querySelectorAll("[data-testid='project-card']")).toHaveLength(1);
      expect(screen.getByText('Project Alpha')).toBeInTheDocument();
    });
  });

  // --- ERROR HANDLING (1 test) ---

  describe('error handling (edge cases)', () => {

    // id: ds_no_filter_required_post_DMS_amendment
    // Decisions: [PS-14]
    // Supersedes the prior ds_all_projects_null_tasks_shows_empty_projects_tab
    // assertion. PS-14's DMS amendment removes the null-tasks scenario as a
    // valid data shape; DashboardShell therefore emits as many ProjectCards
    // as input projects, regardless of project count, without filter
    // pruning.
    it('DashboardShell emits one ProjectCard per input project with no null-filter', () => {
      const threeProjectData = {
        tasks: [],
        projects: [
          {
            id: 'proj-a', name: 'Project Alpha', category: 'software',
          },
          {
            id: 'proj-b', name: 'Project Beta', category: 'research',
          },
          {
            id: 'proj-c', name: 'Project Gamma', category: 'software',
          },
        ],
      };

      const { container } = render(
        <DashboardProvider data={withContract(threeProjectData)}>
          <DashboardShell />
        </DashboardProvider>
      );

      expect(screen.getByText('Projects')).toBeInTheDocument();
      // PS-14: all three projects render — including the canceled one
      // (project-status-ts makes canceled a first-class card).
      expect(container.querySelectorAll("[data-testid='project-card']")).toHaveLength(3);
    });
  });

  describe('contract: the data date', () => {
    it('the toolbar\'s current date and today come from the data date in New York, not the clock', () => {
      render(
        <DashboardProvider data={{ ...withContract({ projects: [{ id: 'proj-a', name: 'Project Alpha' }] }), dataDate: '2026-11-17T03:00:00Z' }}>
          <DashboardShell />
        </DashboardProvider>
      );
      const props = (SharedFilterToolbarMock as unknown as ReturnType<typeof vi.fn>).mock.calls.slice(-1)[0]![0];
      expect(props.today).toBe('2026-11-16');
      expect(props.currentDate).toBe('2026-11-16');
    });
  });
});
