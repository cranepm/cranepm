// typeConfig.test.ts
// Generated from typeconfig-test-specs.yaml
// Decision document: decisions-data-model-schema.md (DMS-46)

import { describe, it, expect } from 'vitest';
import {
  TASK_TYPE_GROUPS,
  PROJECT_TYPE_GROUPS,
  TASK_TYPE_COLOR,
  ALL_TASK_TYPES,
  ALL_PROJECT_TYPES,
  TASK_TYPE_LABELS,
  NEUTRAL_TYPE_COLOR,
  NEUTRAL_TASK_TYPE_ICON,
  NEUTRAL_CATEGORY_ICON,
  taskTypeLabel,
  taskTypeColor,
  taskTypeIcon,
  projectCategoryLabel,
  projectCategoryColor,
  projectCategoryIcon,
} from '../../src/typeConfig';
import { resolveToken } from '../test-utils/tokens';

describe('typeConfig', () => {
  // --- TASK TYPE GROUPS (3 tests) ---

  describe('TASK_TYPE_GROUPS', () => {
    // [DMS-46] tc_task_type_groups_has_four_groups
    it('exports exactly 4 color groups', () => {
      const keys = Object.keys(TASK_TYPE_GROUPS);
      expect(keys).toHaveLength(4);
      expect(keys).toEqual(
        expect.arrayContaining(['Creation', 'Engagement', 'Evaluation', 'Administration'])
      );
    });

    // [DMS-46] tc_task_type_groups_correct_types
    it('each group contains the correct types', () => {
      expect(TASK_TYPE_GROUPS.Creation.types.sort()).toEqual(
        ['analysis', 'code', 'documentation', 'papers']
      );
      expect(TASK_TYPE_GROUPS.Engagement.types.sort()).toEqual(
        ['committee', 'conference', 'meeting']
      );
      expect(TASK_TYPE_GROUPS.Evaluation.types.sort()).toEqual(
        ['review']
      );
      expect(TASK_TYPE_GROUPS.Administration.types.sort()).toEqual(
        ['paperwork', 'training']
      );
    });

    // [DMS-46] tc_task_type_groups_correct_colors
    it('each group maps to the correct Okabe-Ito semantic token', () => {
      expect(TASK_TYPE_GROUPS.Creation.color).toBe(resolveToken('--in-progress'));
      expect(TASK_TYPE_GROUPS.Engagement.color).toBe(resolveToken('--lag'));
      expect(TASK_TYPE_GROUPS.Evaluation.color).toBe(resolveToken('--done'));
      expect(TASK_TYPE_GROUPS.Administration.color).toBe(resolveToken('--not-started'));
    });
  });

  // --- PROJECT TYPE GROUPS (3 tests) ---

  describe('PROJECT_TYPE_GROUPS', () => {
    // [DMS-46] tc_project_type_groups_has_four_groups
    it('exports exactly 4 color groups', () => {
      const keys = Object.keys(PROJECT_TYPE_GROUPS);
      expect(keys).toHaveLength(4);
      expect(keys).toEqual(
        expect.arrayContaining(['Technical', 'Research', 'Service', 'Operations'])
      );
    });

    // [DMS-46] tc_project_type_groups_correct_types
    it('each group contains the correct types', () => {
      expect(PROJECT_TYPE_GROUPS.Technical.types.sort()).toEqual(
        ['infrastructure', 'software']
      );
      expect(PROJECT_TYPE_GROUPS.Research.types.sort()).toEqual(
        ['proposal', 'research']
      );
      expect(PROJECT_TYPE_GROUPS.Service.types.sort()).toEqual(
        ['service']
      );
      expect(PROJECT_TYPE_GROUPS.Operations.types.sort()).toEqual(
        ['admin', 'play', 'travel']
      );
    });

    // [DMS-46] tc_project_type_groups_correct_colors
    it('each group maps to the correct Okabe-Ito semantic token', () => {
      expect(PROJECT_TYPE_GROUPS.Technical.color).toBe(resolveToken('--in-progress'));
      expect(PROJECT_TYPE_GROUPS.Research.color).toBe(resolveToken('--lag'));
      expect(PROJECT_TYPE_GROUPS.Service.color).toBe(resolveToken('--done'));
      expect(PROJECT_TYPE_GROUPS.Operations.color).toBe(resolveToken('--not-started'));
    });
  });

  // --- DERIVED MAPS (4 tests) ---

  describe('derived maps', () => {
    // [DMS-46] tc_task_type_color_maps_all_types
    it('TASK_TYPE_COLOR maps every task type to its group color', () => {
      expect(Object.keys(TASK_TYPE_COLOR)).toHaveLength(10);
      // One spot-check per group
      expect(TASK_TYPE_COLOR.code).toBe(resolveToken('--in-progress'));
      expect(TASK_TYPE_COLOR.papers).toBe(resolveToken('--in-progress'));
      expect(TASK_TYPE_COLOR.conference).toBe(resolveToken('--lag'));
      expect(TASK_TYPE_COLOR.review).toBe(resolveToken('--done'));
      expect(TASK_TYPE_COLOR.paperwork).toBe(resolveToken('--not-started'));
    });

    // [DMS-46] tc_all_task_types_complete
    it('ALL_TASK_TYPES contains exactly 10 types', () => {
      expect(ALL_TASK_TYPES).toHaveLength(10);
      expect(ALL_TASK_TYPES).toEqual(
        expect.arrayContaining([
          'code', 'papers', 'analysis', 'documentation', 'review',
          'committee', 'conference', 'meeting', 'paperwork', 'training',
        ])
      );
    });

    // [DMS-46] tc_all_project_types_complete
    it('ALL_PROJECT_TYPES contains exactly 8 types', () => {
      expect(ALL_PROJECT_TYPES).toHaveLength(8);
      expect(ALL_PROJECT_TYPES).toEqual(
        expect.arrayContaining([
          'software', 'research', 'proposal', 'travel',
          'admin', 'infrastructure', 'service', 'play',
        ])
      );
    });
  });

  // --- LABELS (1 test) ---

  describe('TASK_TYPE_LABELS', () => {
    // [DMS-46] tc_task_type_labels_all_types
    it('maps every task type to a capitalized display label', () => {
      expect(Object.keys(TASK_TYPE_LABELS)).toHaveLength(10);
      expect(TASK_TYPE_LABELS.code).toBe('Code');
      expect(TASK_TYPE_LABELS.papers).toBe('Papers');
      expect(TASK_TYPE_LABELS.analysis).toBe('Analysis');
      expect(TASK_TYPE_LABELS.documentation).toBe('Documentation');
      expect(TASK_TYPE_LABELS.review).toBe('Review');
      expect(TASK_TYPE_LABELS.committee).toBe('Committee');
      expect(TASK_TYPE_LABELS.conference).toBe('Conference');
      expect(TASK_TYPE_LABELS.meeting).toBe('Meeting');
      expect(TASK_TYPE_LABELS.paperwork).toBe('Paperwork');
      expect(TASK_TYPE_LABELS.training).toBe('Training');
    });
  });

  // --- DISJOINTNESS GUARANTEE (1 test) ---

  describe('disjointness', () => {
    // [DMS-46] tc_types_disjoint
    it('ALL_TASK_TYPES and ALL_PROJECT_TYPES have zero overlap', () => {
      expect(Array.isArray(ALL_TASK_TYPES)).toBe(true);
      const taskSet = new Set(ALL_TASK_TYPES);
      const overlap = ALL_PROJECT_TYPES.filter(t => taskSet.has(t));
      expect(overlap).toHaveLength(0);
    });
  });

  // --- GROUP COMPLETENESS (2 tests) ---

  describe('group completeness', () => {
    // [DMS-46] tc_task_groups_cover_all_types
    it('every task type appears in exactly one TASK_TYPE_GROUPS group', () => {
      const flattened = Object.values(TASK_TYPE_GROUPS).flatMap(g => g.types);
      expect(flattened).toHaveLength(10);
      expect(flattened.sort()).toEqual([...ALL_TASK_TYPES].sort());
    });

    // [DMS-46] tc_project_groups_cover_all_types
    it('every project type appears in exactly one PROJECT_TYPE_GROUPS group', () => {
      const flattened = Object.values(PROJECT_TYPE_GROUPS).flatMap(g => g.types);
      expect(flattened).toHaveLength(8);
      expect(flattened.sort()).toEqual([...ALL_PROJECT_TYPES].sort());
    });
  });
});

describe('lookups for open strings', () => {
  it('known task types keep their label, colour and icon', () => {
    expect(taskTypeLabel('code')).toBe('Code');
    expect(taskTypeColor('code')).toBe(resolveToken('--in-progress'));
    expect(taskTypeIcon('code')).toBe('Terminal');
  });

  it('an unknown task type gets a capitalized label, the neutral colour and the neutral icon', () => {
    expect(taskTypeLabel('fieldwork')).toBe('Fieldwork');
    expect(taskTypeColor('fieldwork')).toBe(NEUTRAL_TYPE_COLOR);
    expect(taskTypeIcon('fieldwork')).toBe(NEUTRAL_TASK_TYPE_ICON);
    expect(NEUTRAL_TASK_TYPE_ICON).toBe('CircleQuestionMark');
  });

  it('known project categories keep their label, colour and icon', () => {
    expect(projectCategoryLabel('research')).toBe('Research');
    expect(projectCategoryColor('research')).toBe(resolveToken('--lag'));
    expect(projectCategoryIcon('research')).toBe('ChartLine');
  });

  it('an unknown project category gets a capitalized label, the neutral colour and the neutral icon', () => {
    expect(projectCategoryLabel('outreach')).toBe('Outreach');
    expect(projectCategoryColor('outreach')).toBe(NEUTRAL_TYPE_COLOR);
    expect(projectCategoryIcon('outreach')).toBe(NEUTRAL_CATEGORY_ICON);
    expect(NEUTRAL_CATEGORY_ICON).toBe('FileQuestionMark');
  });
});
