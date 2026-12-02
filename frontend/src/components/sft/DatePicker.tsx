import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  textPrimary,
  textSecondary,
  textMuted,
  bgCard,
  bgRowAlt,
  border as borderToken,
  inProgress,
  slack,
} from '../../tokens';

export interface DatePickerProps {
  currentDate: string;
  onDateChange: (date: string) => void;
  /** "Today" as yyyy-MM-dd: the data file's data date in New York, never the clock. */
  today: string;
  /** The Gantt's zoom level; the arrows step by its unit. Defaults to Month. */
  zoomLevel?: string;
}

const DAY_HEADERS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

function parseDate(dateStr: string): { year: number; month: number; day: number } | null {
  const parts = dateStr.split('-');
  if (parts.length !== 3) return null;
  const year = parseInt(parts[0]!, 10);
  const month = parseInt(parts[1]!, 10);
  const day = parseInt(parts[2]!, 10);
  if (isNaN(year) || isNaN(month) || isNaN(day)) return null;
  if (month < 1 || month > 12) return null;
  if (day < 1 || day > 31) return null;
  return { year, month, day };
}

function formatISODate(year: number, month: number, day: number): string {
  const m = String(month).padStart(2, '0');
  const d = String(day).padStart(2, '0');
  return `${year}-${m}-${d}`;
}

function getDaysInMonth(year: number, month: number): number {
  return new Date(year, month, 0).getDate();
}

function addMonths(year: number, month: number, day: number, delta: number): string {
  let newMonth = month + delta;
  let newYear = year;
  while (newMonth < 1) {
    newMonth += 12;
    newYear -= 1;
  }
  while (newMonth > 12) {
    newMonth -= 12;
    newYear += 1;
  }
  const maxDay = getDaysInMonth(newYear, newMonth);
  const clampedDay = Math.min(day, maxDay);
  return formatISODate(newYear, newMonth, clampedDay);
}

function addDays(year: number, month: number, day: number, delta: number): string {
  const d = new Date(Date.UTC(year, month - 1, day + delta));
  return formatISODate(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate());
}

/** The arrows step by the zoom's unit: a day, a week, a month, a quarter or a year. */
export function stepDate(
  date: { year: number; month: number; day: number },
  zoomLevel: string,
  delta: 1 | -1,
): string {
  switch (zoomLevel.toLowerCase()) {
    case 'day':
      return addDays(date.year, date.month, date.day, delta);
    case 'week':
      return addDays(date.year, date.month, date.day, 7 * delta);
    case 'quarter':
      return addMonths(date.year, date.month, date.day, 3 * delta);
    case 'year':
      return addMonths(date.year, date.month, date.day, 12 * delta);
    default:
      return addMonths(date.year, date.month, date.day, delta);
  }
}

function zoomUnit(zoomLevel: string): string {
  const unit = zoomLevel.toLowerCase();
  return ['day', 'week', 'month', 'quarter', 'year'].includes(unit) ? unit : 'month';
}

function getFirstDayOfWeek(year: number, month: number): number {
  return new Date(year, month - 1, 1).getDay();
}


const calNavButtonStyle: React.CSSProperties = {
  background: bgCard,
  borderColor: borderToken,
  borderStyle: 'solid',
  borderWidth: '1px',
  borderRadius: '4px',
  width: '28px',
  height: '28px',
  color: textSecondary,
  cursor: 'pointer',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: 0,
};

export default function DatePicker({ currentDate, onDateChange, today: todayDate, zoomLevel = 'Month' }: DatePickerProps): React.ReactElement {
  const parsed = parseDate(currentDate);
  const unit = zoomUnit(zoomLevel);
  const [calendarOpen, setCalendarOpen] = useState(false);
  const [viewYear, setViewYear] = useState(parsed?.year ?? 2026);
  const [viewMonth, setViewMonth] = useState(parsed?.month ?? 1);
  const popoverRef = useRef<HTMLDivElement>(null);

  const openCalendar = useCallback(() => {
    if (parsed) {
      setViewYear(parsed.year);
      setViewMonth(parsed.month);
    }
    setCalendarOpen(true);
  }, [parsed]);

  useEffect(() => {
    if (!calendarOpen) return;
    const handler = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setCalendarOpen(false);
      }
    };
    document.addEventListener('click', handler, true);
    return () => document.removeEventListener('click', handler, true);
  }, [calendarOpen]);

  if (!parsed) {
    return (
      <div style={{ display: 'inline-flex' }}>
        <button
          data-testid="time-nav-prev"
          aria-label={`Previous ${unit}`}
          style={{
            borderRadius: '4px 0 0 4px',
            backgroundColor: 'transparent',
            color: textSecondary,
            borderColor: borderToken,
            borderStyle: 'solid',
            borderWidth: '1px',
            cursor: 'pointer',
          }}
        >
          &lt;
        </button>
        <button
          data-testid="time-display"
          style={{
            borderRadius: '0',
            minWidth: '90px',
            color: textPrimary,
            backgroundColor: bgRowAlt,
          }}
        >
          Invalid
        </button>
        <button
          data-testid="time-nav-next"
          aria-label={`Next ${unit}`}
          style={{
            borderRadius: '0 4px 4px 0',
            backgroundColor: 'transparent',
            color: textSecondary,
            borderColor: borderToken,
            borderStyle: 'solid',
            borderWidth: '1px',
            cursor: 'pointer',
          }}
        >
          &gt;
        </button>
      </div>
    );
  }

  const handlePrev = () => {
    onDateChange(stepDate(parsed, zoomLevel, -1));
  };

  const handleNext = () => {
    onDateChange(stepDate(parsed, zoomLevel, 1));
  };

  const navigateCalendar = (delta: number) => {
    // Date wraps the year itself; its months count from 0.
    const d = new Date(viewYear, viewMonth - 1 + delta, 1);
    setViewMonth(d.getMonth() + 1);
    setViewYear(d.getFullYear());
  };

  const handleCalPrevMonth = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigateCalendar(-1);
  };

  const handleCalNextMonth = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigateCalendar(1);
  };

  const handleDayClick = (day: number) => {
    onDateChange(formatISODate(viewYear, viewMonth, day));
    setCalendarOpen(false);
  };

  const daysInViewMonth = getDaysInMonth(viewYear, viewMonth);
  const firstDayOfWeek = getFirstDayOfWeek(viewYear, viewMonth);

  const selectedDay =
    viewYear === parsed.year && viewMonth === parsed.month ? parsed.day : null;

  const today = parseDate(todayDate) ?? { year: 0, month: 0, day: 0 };
  const isViewingTodayMonth = viewYear === today.year && viewMonth === today.month;
  const isTodaySelected =
    parsed.year === today.year &&
    parsed.month === today.month &&
    parsed.day === today.day;

  // The previous month's days that fill the first week; Date wraps January back to December.
  const prevMonthDate = new Date(viewYear, viewMonth - 2, 1);
  const daysInPrevMonth = getDaysInMonth(prevMonthDate.getFullYear(), prevMonthDate.getMonth() + 1);
  const overflowDays: number[] = [];
  for (let i = 0; i < firstDayOfWeek; i++) {
    overflowDays.push(daysInPrevMonth - firstDayOfWeek + 1 + i);
  }

  return (
    <div style={{ display: 'inline-flex', position: 'relative' }}>
      <button
        data-testid="time-nav-prev"
        aria-label={`Previous ${unit}`}
        onClick={handlePrev}
        style={{
          borderRadius: '4px 0 0 4px',
          backgroundColor: bgCard,
          color: textSecondary,
          borderColor: borderToken,
          borderStyle: 'solid',
          borderWidth: '1px',
          cursor: 'pointer',
        }}
      >
        &lt;
      </button>
      <button
        data-testid="time-display"
        onClick={openCalendar}
        style={{
          borderRadius: '0',
          minWidth: '90px',
          color: textPrimary,
          backgroundColor: bgRowAlt,
        }}
      >
        {currentDate}
      </button>
      <button
        data-testid="time-nav-next"
        aria-label={`Next ${unit}`}
        onClick={handleNext}
        style={{
          borderRadius: '0 4px 4px 0',
          backgroundColor: bgCard,
          color: textSecondary,
          borderColor: borderToken,
          borderStyle: 'solid',
          borderWidth: '1px',
          cursor: 'pointer',
        }}
      >
        &gt;
      </button>

      {calendarOpen && (
        <div
          data-testid="calendar-popover"
          ref={popoverRef}
          style={{
            position: 'absolute',
            top: '100%',
            left: 0,
            width: '280px',
            backgroundColor: bgCard,
            borderRadius: '8px',
            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.4)',
            padding: '8px',
            zIndex: 10,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
            <button data-testid="cal-prev-month" aria-label="Previous month" onClick={handleCalPrevMonth} style={calNavButtonStyle}>
              &lt;
            </button>
            <span>{new Date(viewYear, viewMonth - 1, 1).toLocaleString('en-US', { month: 'long' })} {viewYear}</span>
            <button data-testid="cal-next-month" aria-label="Next month" onClick={handleCalNextMonth} style={calNavButtonStyle}>
              &gt;
            </button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', textAlign: 'center' }}>
            {DAY_HEADERS.map((h, idx) => (
              <div
                key={h}
                data-testid={idx === 0 ? 'cal-day-header' : undefined}
                style={{
                  fontSize: '10px',
                  textTransform: 'uppercase' as const,
                  fontWeight: '600',
                  color: textMuted,
                  marginBottom: '4px',
                }}
              >
                {h}
              </div>
            ))}

            {overflowDays.map((d, i) => (
              <div
                key={`overflow-${i}`}
                data-testid={i === 0 ? 'cal-overflow-day' : undefined}
                style={{
                  color: textMuted,
                  pointerEvents: 'none' as const,
                  padding: '4px',
                }}
              >
                {d}
              </div>
            ))}

            {Array.from({ length: daysInViewMonth }, (_, i) => i + 1).map((day) => {
              const isSelected = day === selectedDay;
              const isToday = isViewingTodayMonth && day === today.day;
              const dayStyle: React.CSSProperties = {
                padding: '4px',
                cursor: 'pointer',
                textAlign: 'center',
                borderRadius: '4px',
                color: textPrimary,
              };
              if (isSelected) {
                dayStyle.backgroundColor = inProgress;
              }
              if (isToday && !isSelected) {
                dayStyle.outlineColor = slack;
                dayStyle.outlineWidth = '2px';
                dayStyle.outlineStyle = 'solid';
                dayStyle.outlineOffset = '-2px';
              }
              return (
                <div
                  key={day}
                  data-testid={`cal-day-${day}`}
                  onClick={() => handleDayClick(day)}
                  style={dayStyle}
                >
                  {day}
                </div>
              );
            })}
          </div>

          <button
            data-testid="datepicker-today-button"
            onClick={() => {
              onDateChange(todayDate);
              setCalendarOpen(false);
            }}
            style={{
              width: '100%',
              marginTop: '8px',
              padding: '6px 0',
              background: bgCard,
              color: textSecondary,
              border: `1px solid ${borderToken}`,
              borderRadius: '4px',
              cursor: isTodaySelected ? 'default' : 'pointer',
              opacity: isTodaySelected ? 0.4 : 1,
              fontSize: '13px',
            }}
          >
            Today
          </button>
        </div>
      )}
    </div>
  );
}
