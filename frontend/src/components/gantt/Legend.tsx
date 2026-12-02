import React from 'react';
import {
  bgCard,
  bgSelected,
  bgHover,
  border,
  inProgress,
  done,
  notStarted,
  deadlineKindColors,
  textSecondary,
  criticalPath,
  selection,
  arrowNonCritical,
  slack,
  lag,
  textPrimary,
} from '../../tokens';
import styles from './Legend.module.css';

interface LegendProps {
  visible: boolean;
  onToggle?: () => void;
}

const SWATCH_ROW1_BASE: React.CSSProperties = {
  borderRadius: '3px',
};

const ROW1_ITEMS = [
  // Cancelled tasks are not in the Gantt, so the legend shows three statuses.
  {
    id: 'done',
    label: 'Done',
    swatchStyle: { ...SWATCH_ROW1_BASE, backgroundColor: done },
  },
  {
    id: 'in-progress',
    label: 'In Progress',
    swatchStyle: { ...SWATCH_ROW1_BASE, backgroundColor: inProgress },
  },
  {
    id: 'not-started',
    label: 'Not Started',
    swatchStyle: { ...SWATCH_ROW1_BASE, backgroundColor: notStarted },
  },
  {
    id: 'critical',
    label: 'Critical',
    swatchStyle: {
      ...SWATCH_ROW1_BASE,
      backgroundColor: inProgress,
      borderColor: criticalPath,
      borderWidth: 2,
      borderStyle: 'solid',
    },
  },
  {
    id: 'selected',
    label: 'Selected',
    swatchStyle: {
      ...SWATCH_ROW1_BASE,
      backgroundColor: inProgress,
      borderColor: selection,
      borderWidth: 2,
      borderStyle: 'solid',
    },
  },
];

// sel-crit-task is rendered separately due to its outline style
const SEL_CRIT_TASK_SWATCH_STYLE: React.CSSProperties = {
  borderRadius: '3px',
  backgroundColor: inProgress,
  borderColor: criticalPath,
  borderWidth: 2,
  borderStyle: 'solid',
  outlineColor: selection,
  outlineWidth: 2,
  outlineStyle: 'solid',
};

const ARROW_LINE_STYLE: React.CSSProperties = {
  height: '2px',
};

const SLACK_SWATCH_STYLE: React.CSSProperties = {
  backgroundColor: 'rgba(86, 180, 233, 0.15)',
  borderStyle: 'dashed',
  borderColor: slack,
  borderWidth: 1,
  borderRadius: '2px',
};

const LAG_SWATCH_STYLE: React.CSSProperties = {
  backgroundColor: 'rgba(230, 159, 0, 0.15)',
  borderStyle: 'dashed',
  borderColor: lag,
  borderWidth: 1,
  borderRadius: '2px',
};

// Overrun: hatch coloured by the kind of the deadline that binds, own or later; neutral when
// none in the file binds.
function overrunSwatchStyle(color: string): React.CSSProperties {
  return {
    backgroundImage: `repeating-linear-gradient(135deg, ${color} 0 2px, transparent 2px 6px)`,
    borderStyle: 'solid',
    borderColor: color,
    borderWidth: 1,
    borderRadius: '2px',
  };
}

const OVERRUN_ITEMS = [
  { id: 'overrun-hard', label: 'Overrun (hard)', color: deadlineKindColors.hard!, kind: 'hard' },
  { id: 'overrun-soft', label: 'Overrun (soft)', color: deadlineKindColors.soft!, kind: 'soft' },
  { id: 'overrun-unbound', label: 'Overrun (deadline not shown)', color: textSecondary, kind: undefined },
];

const TODAY_SWATCH_STYLE: React.CSSProperties = {
  width: '2px',
  height: '20px',
  backgroundImage: 'repeating-linear-gradient(180deg, var(--selection) 0 5px, transparent 5px 8px)',
};

const MILESTONE_SWATCH_STYLE: React.CSSProperties = {
  backgroundColor: notStarted,
  transform: 'rotate(45deg)',
  width: '16px',
  height: '16px',
  borderRadius: '2px',
};

const Legend: React.FC<LegendProps> = ({ visible, onToggle }) => {
  const toggleStyle: React.CSSProperties = visible
    ? {
        backgroundColor: bgSelected,
        color: textPrimary,
        borderColor: border,
        borderWidth: 1,
        borderStyle: 'solid',
        fontSize: '10px',
      }
    : {
        borderColor: border,
        borderWidth: 1,
        borderStyle: 'solid',
        backgroundColor: bgHover,
        color: textPrimary,
        fontSize: '10px',
      };

  return (
    <div
      data-testid="gantt-legend"
      className={styles.container}
      style={{
        backgroundColor: bgCard,
        borderTopColor: border,
        borderTopWidth: 1,
        borderTopStyle: 'solid',
        gap: '8px',
      }}
    >
      <button
        data-testid="legend-toggle"
        className={styles.toggle}
        style={toggleStyle}
        onClick={() => onToggle?.()}
      >
        Legend
      </button>
      {visible && (
        <div className={styles.content}>
          <div data-testid="legend-row-1" className={styles.row}>
            {ROW1_ITEMS.map((item) => (
              <div key={item.id} data-testid={`legend-item-${item.id}`} className={styles.item}>
                <span
                  data-testid={`legend-swatch-${item.id}`}
                  className={styles.swatch}
                  style={item.swatchStyle}
                />
                <span className={styles.label}>{item.label}</span>
              </div>
            ))}
            <div
              data-testid="legend-item-sel-crit-task"
              className={styles.item}
            >
              <span
                data-testid="legend-swatch-sel-crit-task"
                className={styles.swatch}
                style={SEL_CRIT_TASK_SWATCH_STYLE}
              />
              <span className={styles.label}>Sel+Crit</span>
            </div>
          </div>
          <div data-testid="legend-row-2" className={styles.row}>
            <div data-testid="legend-item-non-crit" className={styles.item}>
              <span
                data-testid="legend-swatch-non-crit"
                className={styles.arrowSwatch}
                style={{ ...ARROW_LINE_STYLE, backgroundColor: arrowNonCritical }}
              />
              <span className={styles.label}>Non-crit</span>
            </div>
            <div data-testid="legend-item-crit" className={styles.item}>
              <span
                data-testid="legend-swatch-crit"
                className={styles.arrowSwatch}
                style={{ ...ARROW_LINE_STYLE, backgroundColor: criticalPath }}
              />
              <span className={styles.label}>Crit</span>
            </div>
            <div data-testid="legend-item-sel-arrow" className={styles.item}>
              <span
                data-testid="legend-swatch-sel-arrow"
                className={styles.arrowSwatch}
                style={{ ...ARROW_LINE_STYLE, backgroundColor: selection }}
              />
              <span className={styles.label}>Selected</span>
            </div>
            <div data-testid="legend-item-sel-crit" className={styles.item}>
              <span
                data-testid="legend-swatch-sel-crit"
                className={styles.dualDashSwatch}
                style={{
                  width: '24px',
                  height: '2px',
                  display: 'inline-block',
                  backgroundImage: 'repeating-linear-gradient(90deg, var(--critical-path) 0 12px, var(--selection) 12px 24px)',
                }}
              />
              <span className={styles.label}>Sel+Crit</span>
            </div>
            <div data-testid="legend-item-slack" className={styles.item}>
              <span
                data-testid="legend-swatch-slack"
                className={styles.swatch}
                style={SLACK_SWATCH_STYLE}
              />
              <span className={styles.label}>Slack</span>
            </div>
            <div data-testid="legend-item-lag" className={styles.item}>
              <span
                data-testid="legend-swatch-lag"
                className={styles.swatch}
                style={{ ...LAG_SWATCH_STYLE, display: 'flex', alignItems: 'center', justifyContent: 'center' }}
              >
                <span style={{ fontSize: '7px', color: 'var(--text-primary)', height: '100%', display: 'flex', alignItems: 'center' }}>+1h</span>
              </span>
              <span className={styles.label}>Lag</span>
            </div>
            {/* Overrun bands mark negative float */}
            {OVERRUN_ITEMS.map((item) => (
              <div key={item.id} data-testid={`legend-item-${item.id}`} data-deadline-kind={item.kind} className={styles.item}>
                <span
                  data-testid={`legend-swatch-${item.id}`}
                  className={styles.swatch}
                  style={overrunSwatchStyle(item.color)}
                />
                <span className={styles.label}>{item.label}</span>
              </div>
            ))}
            <div data-testid="legend-item-today" className={styles.item}>
              <span
                data-testid="legend-swatch-today"
                className={styles.todaySwatch}
                style={TODAY_SWATCH_STYLE}
              />
              <span className={styles.label}>Today</span>
            </div>
            <div data-testid="legend-item-milestone" className={styles.item}>
              <span
                data-testid="legend-swatch-milestone"
                className={styles.milestoneSwatch}
                style={MILESTONE_SWATCH_STYLE}
              />
              <span className={styles.label}>Milestone</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Legend;
