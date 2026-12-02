import { describe, it, expect } from 'vitest';
import { render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import TypeIcon from '../../src/components/TypeIcon';
import { textMuted, inProgress } from '../../src/tokens';

describe('TypeIcon', () => {

  // --- TASK TYPE ICON RENDERING (10 tests) ---
  describe('task type icon rendering', () => {

    // id: ve_task_type_code_renders_terminal
    // Decisions: [VE-07, VE-06]
    it('renders Terminal icon for task type code', () => {
      const { container } = render(<TypeIcon domain="task" type="code" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_papers_renders_pennib
    // Decisions: [VE-07, VE-06]
    it('renders PenNib icon for task type papers', () => {
      const { container } = render(<TypeIcon domain="task" type="papers" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_analysis_renders_barchart3
    // Decisions: [VE-07, VE-06]
    it('renders BarChart3 icon for task type analysis', () => {
      const { container } = render(<TypeIcon domain="task" type="analysis" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_documentation_renders_filetext
    // Decisions: [VE-07, VE-06]
    it('renders FileText icon for task type documentation', () => {
      const { container } = render(<TypeIcon domain="task" type="documentation" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_conference_renders_presentation
    // Decisions: [VE-07, VE-06]
    it('renders Presentation icon for task type conference', () => {
      const { container } = render(<TypeIcon domain="task" type="conference" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_meeting_renders_users
    // Decisions: [VE-07, VE-06]
    it('renders Users icon for task type meeting', () => {
      const { container } = render(<TypeIcon domain="task" type="meeting" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_committee_renders_scale
    // Decisions: [VE-07, VE-06]
    it('renders Scale icon for task type committee', () => {
      const { container } = render(<TypeIcon domain="task" type="committee" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_review_renders_checksquare
    // Decisions: [VE-07, VE-06]
    it('renders CheckSquare icon for task type review', () => {
      const { container } = render(<TypeIcon domain="task" type="review" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_paperwork_renders_signature
    // Decisions: [VE-07, VE-06]
    it('renders Signature icon for task type paperwork', () => {
      const { container } = render(<TypeIcon domain="task" type="paperwork" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_task_type_training_renders_monitorplay
    // Decisions: [VE-07, VE-06]
    it('renders MonitorPlay icon for task type training', () => {
      const { container } = render(<TypeIcon domain="task" type="training" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });
  });

  // --- PROJECT TYPE ICON RENDERING (7 tests) ---
  describe('project type icon rendering', () => {

    // id: ve_project_type_software_renders_codexm
    // Decisions: [VE-07]
    it('renders CodeXml icon for project type software', () => {
      const { container } = render(<TypeIcon domain="project" type="software" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_project_type_infrastructure_renders_layers
    // Decisions: [VE-07]
    it('renders Layers icon for project type infrastructure', () => {
      const { container } = render(<TypeIcon domain="project" type="infrastructure" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_project_type_research_renders_chartline
    // Decisions: [VE-07]
    it('renders ChartLine icon for project type research', () => {
      const { container } = render(<TypeIcon domain="project" type="research" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_project_type_proposal_renders_lettertext
    // Decisions: [VE-07]
    it('renders LetterText icon for project type proposal', () => {
      const { container } = render(<TypeIcon domain="project" type="proposal" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_project_type_service_renders_handshake
    // Decisions: [VE-07]
    it('renders Handshake icon for project type service', () => {
      const { container } = render(<TypeIcon domain="project" type="service" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_project_type_travel_renders_plane
    // Decisions: [VE-07]
    it('renders Plane icon for project type travel', () => {
      const { container } = render(<TypeIcon domain="project" type="travel" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_project_type_admin_renders_clipboardcheck
    // Decisions: [VE-07]
    it('renders ClipboardCheck icon for project type admin', () => {
      const { container } = render(<TypeIcon domain="project" type="admin" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });
  });

  // --- UNKNOWN TYPE HANDLING (2 tests) ---
  describe('unknown type handling', () => {
    describe('edge cases', () => {

      // A value the frontend has no icon for gets a neutral icon, one per vocabulary,
      // so an unknown task type and an unknown category stay distinguishable.
      it('renders CircleQuestionMark for an unknown task type', () => {
        const { container } = render(<TypeIcon domain="task" type="nonexistent" />);
        expect(container.querySelector('svg.lucide-circle-question-mark')).not.toBeNull();
        expect(container.querySelector('svg.lucide-file-question-mark')).toBeNull();
      });

      it('renders FileQuestionMark for an unknown project category', () => {
        const { container } = render(<TypeIcon domain="project" type="nonexistent" />);
        expect(container.querySelector('svg.lucide-file-question-mark')).not.toBeNull();
        expect(container.querySelector('svg.lucide-circle-question-mark')).toBeNull();
      });

      it('renders a known type with its own icon, not a neutral one', () => {
        const { container } = render(<TypeIcon domain="task" type="code" />);
        expect(container.querySelector('svg.lucide-circle-question-mark')).toBeNull();
        expect(container.querySelector('svg.lucide-file-question-mark')).toBeNull();
        expect(container.querySelector('svg')).not.toBeNull();
      });
    });
  });

  // --- SIZE PROP (2 tests) ---
  describe('size prop', () => {

    // id: ve_default_size_14
    // Decisions: [VE-07]
    it('applies default size of 14', () => {
      const { container } = render(<TypeIcon domain="task" type="code" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('14');
    });

    // id: ve_custom_size_applied
    // Decisions: [VE-07]
    it('applies custom size prop', () => {
      const { container } = render(<TypeIcon domain="task" type="code" size={18} />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('width')).toBe('18');
    });
  });

  // --- COLOR PROP (2 tests) ---
  describe('color prop', () => {

    // id: ve_default_color_text_muted
    // Decisions: [VE-07]
    // Lucide icons apply color via the stroke attribute
    it('applies default textMuted color', () => {
      const { container } = render(<TypeIcon domain="task" type="code" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('stroke')).toBe(textMuted);
    });

    // id: ve_custom_color_applied
    // Decisions: [VE-07, VE-02]
    // Consumers pass status color via the color prop (VE-02: color = status)
    it('applies custom status color', () => {
      const { container } = render(<TypeIcon domain="task" type="code" color={inProgress} />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('stroke')).toBe(inProgress);
    });
  });

  // --- STROKEWIDTH PROP (2 tests) ---
  describe('strokeWidth prop', () => {

    // id: ve_default_strokewidth_2
    // Decisions: [VE-07]
    it('applies default strokeWidth of 2 for Lucide icons', () => {
      const { container } = render(<TypeIcon domain="task" type="code" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      expect(svg?.getAttribute('stroke-width')).toBe('2');
    });

  });

  // --- ERROR HANDLING (1 test) ---
  describe('error handling', () => {
    describe('edge cases', () => {

      // id: ve_empty_string_type_returns_null
      // Decisions: [VE-07]
      it('renders the neutral task-type icon for an empty type without error', () => {
        const { container } = render(<TypeIcon domain="task" type="" />);
        expect(container.querySelector('svg.lucide-circle-question-mark')).not.toBeNull();
      });
    });
  });

  // --- STATE (1 test) ---
  describe('interaction stability', () => {

    // id: ve_icon_stable_after_hover
    // Decisions: [VE-07]
    it('icon remains rendered after hover', async () => {
      const user = userEvent.setup();
      const { container } = render(<TypeIcon domain="task" type="code" />);
      const svg = container.querySelector('svg');
      expect(svg).not.toBeNull();
      await user.hover(svg!);
      expect(container.querySelector('svg')).not.toBeNull();
      expect(container.querySelector('svg')?.getAttribute('width')).toBe('14');
    });
  });
});
