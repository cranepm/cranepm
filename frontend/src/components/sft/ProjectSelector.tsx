import { useState, useRef, useEffect, useMemo } from 'react';
import MathText from '../MathText';
import {
  bgPage,
  bgCard,
  bgHover,
  bgSelected,
  border,
  done as complete,
  textSecondary,
  textPrimary,
} from '../../tokens';
import styles from './ProjectSelector.module.css';

export interface Project {
  id: string;
  name: string;
}

export interface ProjectSelectorProps {
  projects: Project[];
  selectedProjectIds: string[];
  onProjectChange: (ids: string[]) => void;
}

function getDisplayText(
  projects: Project[],
  selectedProjectIds: string[],
  isOpen: boolean,
): string {
  const count = selectedProjectIds.length;
  if (count === 0) {
    return 'All';
  }
  if (count === 1) {
    // While the dropdown is open the trigger shows the count, not the name, so the name's
    // text appears once, in its dropdown item.
    if (isOpen) {
      return '1';
    }
    const match = projects.find((p) => p.id === selectedProjectIds[0]);
    if (match) {
      return match.name;
    }
    return '1';
  }
  return `${count}`;
}

export default function ProjectSelector({
  projects,
  selectedProjectIds,
  onProjectChange,
}: ProjectSelectorProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [hoveredItemId, setHoveredItemId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const containerRef = useRef<HTMLDivElement>(null);
  const searchInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    const handler = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
        setSearchQuery('');
      }
    };
    document.addEventListener('click', handler, true);
    return () => document.removeEventListener('click', handler, true);
  }, [isOpen]);

  useEffect(() => {
    if (isOpen && searchInputRef.current) {
      searchInputRef.current.focus();
    }
  }, [isOpen]);

  const sortedFilteredProjects = useMemo(() => {
    const sorted = [...projects].sort((a, b) =>
      a.name.localeCompare(b.name, undefined, { sensitivity: 'base' })
    );
    if (!searchQuery) return sorted;
    const lower = searchQuery.toLowerCase();
    return sorted.filter((p) => p.name.toLowerCase().includes(lower));
  }, [projects, searchQuery]);

  const isFilterActive = selectedProjectIds.length > 0;
  const displayText = getDisplayText(projects, selectedProjectIds, isOpen);

  const handleToggle = () => {
    setIsOpen((prev) => {
      if (prev) setSearchQuery('');
      return !prev;
    });
  };

  const handleItemClick = (projectId: string) => {
    if (selectedProjectIds.includes(projectId)) {
      onProjectChange(
        selectedProjectIds.filter((id) => id !== projectId),
      );
    } else {
      onProjectChange([...selectedProjectIds, projectId]);
    }
  };

  return (
    <div ref={containerRef} data-testid="project-selector" style={{ position: 'relative' }}>
      <button
        data-testid="project-dropdown-trigger"
        onClick={handleToggle}
        style={{
          backgroundColor: isFilterActive ? bgSelected : bgPage,
          borderColor: border,
          borderStyle: 'solid',
          borderWidth: '1px',
          borderRadius: '4px',
          color: isFilterActive ? textPrimary : textSecondary,
          cursor: 'pointer',
          padding: '6px 12px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
        }}
      >
        <MathText>{displayText}</MathText>
        {isFilterActive && (
          <span
            data-testid="project-clear-button"
            onClick={(e) => {
              e.stopPropagation();
              onProjectChange([]);
            }}
            style={{
              background: 'transparent',
              border: 'none',
              color: textSecondary,
              cursor: 'pointer',
              fontSize: '14px',
              lineHeight: '1',
              padding: '0 0 0 4px',
            }}
            onMouseEnter={(e) => {
              (e.target as HTMLElement).style.color = textPrimary;
            }}
            onMouseLeave={(e) => {
              (e.target as HTMLElement).style.color = textSecondary;
            }}
          >
            ×
          </span>
        )}
      </button>
      {isOpen && (
        <div
          data-testid="project-dropdown-menu"
          style={{
            backgroundColor: bgCard,
            borderColor: border,
            borderStyle: 'solid',
            borderWidth: '1px',
            borderRadius: '8px',
            boxShadow: '0 8px 24px rgba(0, 0, 0, 0.4)',
            padding: '4px 0',
            position: 'absolute',
            zIndex: 10,
          }}
        >
          <input
            ref={searchInputRef}
            data-testid="project-search-input"
            type="text"
            className={styles.searchInput}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search projects..."
            style={{
              backgroundColor: bgPage,
              borderColor: border,
              borderStyle: 'solid',
              borderWidth: '1px',
              borderRadius: '4px',
              color: textPrimary,
              padding: '6px 12px',
              margin: '4px 8px',
              width: 'calc(100% - 16px)',
              outline: 'none',
              boxSizing: 'border-box' as const,
            }}
          />
          <div
            data-testid="project-items-scroll"
            style={{
              maxHeight: '300px',
              overflowY: 'auto',
            }}
          >
            {sortedFilteredProjects.map((project) => {
              const isSelected = selectedProjectIds.includes(project.id);
              return (
                <div
                  key={project.id}
                  data-testid={`project-item-${project.id}`}
                  onClick={() => handleItemClick(project.id)}
                  onMouseEnter={() => setHoveredItemId(project.id)}
                  onMouseLeave={() => setHoveredItemId(null)}
                  style={{
                    padding: '8px 12px',
                    color: textPrimary,
                    cursor: 'pointer',
                    backgroundColor: hoveredItemId === project.id ? bgHover : bgPage,
                  }}
                >
                  {isSelected && (
                    <span
                      data-testid="project-checkmark"
                      style={{ color: complete }}
                    >
                      {'\u2713'}
                    </span>
                  )}
                  <MathText>{project.name}</MathText>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
