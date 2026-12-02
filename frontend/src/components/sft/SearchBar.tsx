import React, { useState, useRef, useCallback } from 'react';
import {
  bgPage,
  bgActiveTint,
  border,
  textPrimary,
  textMuted,
  textSecondary,
  inProgress,
  bgHover,
} from '../../tokens';
import styles from './SearchBar.module.css';

export interface SearchBarProps {
  searchQuery?: string;
  onSearchChange: (value: string) => void;
  caseSensitive: boolean;
  onCaseSensitiveChange: (value: boolean) => void;
}

const DEBOUNCE_MS = 300;
const ACTIVATION_KEYS = new Set([' ', 'Enter']);

export default function SearchBar({
  searchQuery,
  onSearchChange,
  caseSensitive,
  onCaseSensitiveChange,
}: SearchBarProps): React.ReactElement {
  const effectiveSearchTerm = searchQuery ?? '';
  const [localValue, setLocalValue] = useState(effectiveSearchTerm);
  // When the parent changes the query (Clear Filters), the box follows it.
  const [prevSearchTerm, setPrevSearchTerm] = useState(effectiveSearchTerm);
  if (effectiveSearchTerm !== prevSearchTerm) {
    setPrevSearchTerm(effectiveSearchTerm);
    setLocalValue(effectiveSearchTerm);
  }
  const [isFocused, setIsFocused] = useState(false);
  const [clearBtnHovered, setClearBtnHovered] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const newValue = e.target.value;
      setLocalValue(newValue);

      if (timerRef.current !== null) {
        clearTimeout(timerRef.current);
      }

      timerRef.current = setTimeout(() => {
        onSearchChange(newValue);
        timerRef.current = null;
      }, DEBOUNCE_MS);
    },
    [onSearchChange],
  );

  const handleClear = useCallback(() => {
    setLocalValue('');
    clearTimeout(timerRef.current as ReturnType<typeof setTimeout>);
    timerRef.current = null;
    onSearchChange('');
  }, [onSearchChange]);

  const handleCaseToggle = useCallback(() => {
    onCaseSensitiveChange(!caseSensitive);
  }, [caseSensitive, onCaseSensitiveChange]);

  const handleCaseToggleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      ACTIVATION_KEYS.has(e.key) && onCaseSensitiveChange(!caseSensitive);
    },
    [caseSensitive, onCaseSensitiveChange],
  );

  const handleClearKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      ACTIVATION_KEYS.has(e.key) && handleClear();
    },
    [handleClear],
  );

  const inputStyle: React.CSSProperties = {
    backgroundColor: bgPage,
    borderColor: isFocused ? inProgress : border,
    color: textPrimary,
    borderRadius: '4px',
    borderWidth: '1px',
    borderStyle: 'solid',
    minWidth: '200px',
    padding: '6px 12px',
    outline: isFocused ? 'none' : undefined,
    boxShadow: isFocused ? `0 0 0 1px ${inProgress}` : undefined,
  };

  const clearBtnStyle: React.CSSProperties = {
    width: '16px',
    height: '16px',
    borderRadius: '50%',
    color: clearBtnHovered ? textPrimary : textSecondary,
    backgroundColor: clearBtnHovered ? bgHover : 'transparent',
    border: 'none',
    fontSize: '12px',
    cursor: 'pointer',
    padding: 0,
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
  };

  const caseToggleStyle: React.CSSProperties = {
    color: caseSensitive ? textPrimary : textMuted,
    borderColor: caseSensitive ? inProgress : border,
    borderRadius: '4px',
    borderWidth: '1px',
    borderStyle: 'solid',
    backgroundColor: caseSensitive ? bgActiveTint : bgPage,
    fontWeight: 600,
    fontSize: '12px',
    cursor: 'pointer',
    padding: '2px 6px',
  };

  const clearBtnRef = useRef<HTMLButtonElement>(null);

  return (
    <div data-testid="search-bar" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
      <input
        data-testid="search-input"
        type="text"
        className={styles.searchInput}
        value={localValue}
        onChange={handleInputChange}
        onFocus={() => setIsFocused(true)}
        onBlur={() => setIsFocused(false)}
        onKeyDown={(e) => {
          if (e.key === 'Tab' && !e.shiftKey && localValue && clearBtnRef.current) {
            e.preventDefault();
            clearBtnRef.current.focus();
          }
        }}
        style={inputStyle}
      />
      {localValue && (
        <button
          ref={clearBtnRef}
          data-testid="search-clear-btn"
          onClick={handleClear}
          onKeyDown={handleClearKeyDown}
          onMouseEnter={() => setClearBtnHovered(true)}
          onMouseLeave={() => setClearBtnHovered(false)}
          style={clearBtnStyle}
          type="button"
        >
          &#x2715;
        </button>
      )}
      <button
        data-testid="match-case-toggle"
        data-active={String(caseSensitive)}
        onClick={handleCaseToggle}
        onKeyDown={handleCaseToggleKeyDown}
        style={caseToggleStyle}
        type="button"
      >
        Aa
      </button>
    </div>
  );
}
