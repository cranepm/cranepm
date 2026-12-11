import { useState } from 'react';
import { BookOpen } from 'lucide-react';
import {
  bgPage,
  bgCard,
  textPrimary,
  textSecondary,
  border,
  inProgress,
  link,
  fontUi,
} from '../tokens';
import { DISPLAY_NAME, MANUAL_URL } from '../brand';
// The crane for dark surfaces, from brand/ (the assets' one home); the build copies it.
import markDark from '../../../brand/svg/mark-dark.svg';
import { useDashboardContext } from '../context/DashboardContext';
import type { TabId } from '../context/DashboardContext';
import { dateInNY } from '../utils/dateUtils';
import ProjectCard from './ProjectCard';
import KeyboardLegend from './KeyboardLegend';
import GanttChart from './GanttChart';
import TasksTab from './TasksTab';
import TodayView from './TodayView';
import CalendarView from './CalendarView';
import SharedFilterToolbar from './SharedFilterToolbar';
import { matchesAnyText } from '../utils/searchUtils';

export interface DashboardShellProps {}

// The views' tabs in their order; Projects opens first.
const TABS: { id: TabId; label: string }[] = [
  { id: 'projects', label: 'Projects' },
  { id: 'today', label: 'Today' },
  { id: 'calendar', label: 'Calendar' },
  { id: 'gantt', label: 'Gantt' },
  { id: 'tasks', label: 'Tasks' },
];

// Today and the calendar view show the whole schedule's day and span; the filters act on the other tabs.
const FILTERED_TABS: readonly TabId[] = ['projects', 'gantt', 'tasks'];

export default function DashboardShell() {
  const [hoveredTab, setHoveredTab] = useState<string | null>(null);
  const [showKeyboardLegend, setShowKeyboardLegend] = useState(false);

  const {
    projects,
    tasks,
    searchQuery,
    searchOptions,
    setSearchQuery,
    setSearchOptions,
    dataDate,
    activeTab,
    setActiveTab,
    zoomLevel,
    setZoomLevel,
    selectedProjectIds,
    setSelectedProjectIds,
    filterState,
    setFilterState,
    hierarchyDepthCap,
    setHierarchyDepthCap,
    readyFilter,
    setReadyFilter,
    filterBadgeCount,
  } = useDashboardContext();

  // Local UI state (not shared). "Today" is the file's data date in New York, never the clock.
  const [currentDate, setCurrentDate] = useState(() => dateInNY(dataDate));
  const [scrollTrigger, setScrollTrigger] = useState(0);

  const sftProps = {
    projects,
    selectedProjectIds,
    onProjectChange: setSelectedProjectIds,
    zoomLevel,
    onZoomChange: setZoomLevel,
    currentDate,
    onDateChange: (date: string) => { setCurrentDate(date); setScrollTrigger(n => n + 1); },
    filterState,
    onFilterChange: setFilterState,
    filterBadgeCount,
    searchQuery,
    onSearchChange: setSearchQuery,
    searchOptions,
    onSearchOptionsChange: setSearchOptions,
    onShowShortcuts: () => setShowKeyboardLegend(prev => !prev),
    hierarchyDepthCap,
    onHierarchyDepthCapChange: setHierarchyDepthCap,
    readyFilter,
    onReadyFilterChange: setReadyFilter,
    taskTypes: tasks.flatMap(t => (t.type === null ? [] : [t.type])),
    projectCategories: projects.map(p => p.category),
    today: dateInNY(dataDate),
    // The Gantt draws no cancelled task, so its status filter offers no cancelled chip.
    hiddenStatuses: activeTab === 'gantt' ? ['cancelled'] : [],
    // Zoom and the date picker act only on the Gantt.
    showTimeControls: activeTab === 'gantt',
  };

  function getTabColor(tabId: TabId): string {
    if (tabId === activeTab) return inProgress;
    if (tabId === hoveredTab) return textPrimary;
    return textSecondary;
  }

  return (
    <div
      data-testid="dashboard-shell"
      style={{
        backgroundColor: bgPage,
        color: textPrimary,
        fontFamily: fontUi,
        height: '100vh',
        display: 'flex',
        flexDirection: 'column' as const,
        overflow: 'hidden',
        lineHeight: '1.5',
        boxSizing: 'border-box',
      }}
    >
      <header
        className="dashboard-header"
        style={{
          flexShrink: 0,
          zIndex: 100,
          backgroundColor: bgCard,
          borderBottomColor: border,
          borderBottomWidth: '1px',
          borderBottomStyle: 'solid',
          padding: '8px 24px',
        }}
      >
        <nav
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '4px',
            borderBottomColor: border,
            borderBottomWidth: '1px',
            borderBottomStyle: 'solid',
          }}
        >
          {/* The mark beside the name; on a narrow screen the name is hidden but still read (global.css),
              and the mark, decorative, is not, so a screen reader hears the name once. */}
          <div
            className="dashboard-title"
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              fontSize: '18px',
              fontWeight: 600,
              marginRight: '16px',
            }}
          >
            <img src={markDark} alt="" width={27} height={28} style={{ display: 'block' }} />
            <span className="dashboard-title-name">{DISPLAY_NAME}</span>
          </div>
          {TABS.map((tab) => (
            <button
              key={tab.id}
              data-tab={tab.id}
              onClick={() => setActiveTab(tab.id)}
              onMouseEnter={() => setHoveredTab(tab.id)}
              style={{
                background: 'transparent',
                border: 'none',
                color: getTabColor(tab.id),
                fontSize: '13px',
                fontWeight: tab.id === activeTab ? 500 : 400,
                padding: '6px 16px',
                cursor: 'pointer',
                marginBottom: '-1px',
                borderBottomWidth: '2px',
                borderBottomStyle: 'solid',
                borderBottomColor:
                  tab.id === activeTab ? inProgress : 'transparent',
                fontFamily: 'inherit',
              }}
            >
              {tab.label}
            </button>
          ))}
          {/* The manual, at the row's end, on every tab, since the filter toolbar shows on some alone. On a
              narrow screen the label is hidden as the name is (global.css); the link's name stays whole. */}
          <a
            className="dashboard-manual-link"
            href={MANUAL_URL}
            target="_blank"
            rel="noopener"
            aria-label="Manual (opens in a new tab)"
            style={{
              marginLeft: 'auto',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              color: link,
              fontSize: '13px',
              padding: '6px 8px',
              textDecoration: 'none',
            }}
          >
            <BookOpen size={14} aria-hidden="true" />
            <span className="dashboard-manual-link-label">Manual</span>
          </a>
        </nav>
        {FILTERED_TABS.includes(activeTab) && <SharedFilterToolbar {...sftProps} />}
      </header>
      <main className="main-content" style={{ flex: 1, overflowY: 'auto', minHeight: 0, padding: '24px' }}>
        <div
          id="tab-projects"
          style={{ display: activeTab === 'projects' ? 'block' : 'none' }}
        >
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '16px' }}>
          {projects
            .filter(p => filterState.categories[p.category] !== false)
            .filter(p => selectedProjectIds.length === 0 || selectedProjectIds.includes(p.id))
            .filter(p => matchesAnyText([p.name, p.goal ?? ''], searchQuery, searchOptions))
            .map((project) => (
            <ProjectCard
              key={project.id}
              project={project}
              isSelected={selectedProjectIds.includes(project.id)}
              onSelect={(id) => { setSelectedProjectIds([id]); setActiveTab('tasks'); }}
            />
          ))}
          </div>
        </div>
        <div
          id="tab-gantt"
          style={{ display: activeTab === 'gantt' ? 'block' : 'none', height: '100%' }}
        >
          <GanttChart currentDate={currentDate} scrollTrigger={scrollTrigger} />
        </div>
        <div
          id="tab-tasks"
          style={{ display: activeTab === 'tasks' ? 'block' : 'none', height: '100%' }}
        >
          <TasksTab />
        </div>
        <div id="tab-today" style={{ display: activeTab === 'today' ? 'block' : 'none' }}>
          <TodayView />
        </div>
        <div id="tab-calendar" style={{ display: activeTab === 'calendar' ? 'block' : 'none' }}>
          <CalendarView />
        </div>
      </main>
      <KeyboardLegend open={showKeyboardLegend} onClose={() => setShowKeyboardLegend(false)} tab={activeTab} />
    </div>
  );
}
