// SFTZoomControls.test.tsx
// Generated from sft-zoomcontrols-test-specs.yaml
// Decision document: decisions-sharedfiltertoolbar.md
// SFT-88 revised: no zoom label; label is parent's concern

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import SFTZoomControls from '../../../src/components/sft/SFTZoomControls';
import { resolveToken } from '../../test-utils/tokens';

describe('SFTZoomControls', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- RENDERING: STRUCTURE AND CONTENT (4 tests) ---

  describe('rendering: structure and content', () => {
    // Decisions: [SFT-83, SFT-08, SFT-126] - Dropdown trigger displays current zoom level name
    it('Zoom dropdown trigger displays the current zoom level name', () => {
      // id: szc_renders_dropdown_with_current_level
      const props = {
        zoomLevel: 'Week',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByTestId('zoom-dropdown')).toBeInTheDocument();
      expect(screen.getByText('Week')).toBeInTheDocument();
    });

    // Decisions: [SFT-08, SFT-83, SFT-126] - Dropdown menu lists all five zoom level options
    it('Zoom dropdown menu lists all five zoom level options', () => {
      // id: szc_dropdown_renders_five_options
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByTestId('zoom-dropdown')).toBeInTheDocument();
      expect(screen.getByText('Year')).toBeInTheDocument();
      expect(screen.getByText('Quarter')).toBeInTheDocument();
      expect(screen.getByText('Month')).toBeInTheDocument();
      expect(screen.getByText('Week')).toBeInTheDocument();
      expect(screen.getByText('Day')).toBeInTheDocument();
    });

    // Decisions: [SFT-126] - No step buttons (+/-) render per SFT-126 dropdown-only
    it('No step buttons (+/-) render per SFT-126 dropdown-only', () => {
      // id: szc_no_step_buttons_rendered
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByTestId('zoom-dropdown')).toBeInTheDocument();
      expect(screen.queryByTestId('zoom-out-btn')).not.toBeInTheDocument();
      expect(screen.queryByTestId('zoom-in-btn')).not.toBeInTheDocument();
    });

    // Decisions: [SFT-88, SFT-83] - Zoom controls wrapped in control-group container
    it('Zoom controls are wrapped in a control-group container element', () => {
      // id: szc_control_group_container_exists
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByTestId('sft-zoom-controls')).toBeInTheDocument();
      expect(screen.queryByTestId('zoom-label')).not.toBeInTheDocument();
    });
  });

  // --- INTERACTIONS: CALLBACKS (1 test) ---

  describe('interactions: callbacks', () => {
    // Decisions: [SFT-83, SFT-08, SFT-126] - Selecting a zoom level fires onZoomChange
    it('Selecting a zoom level from the dropdown calls onZoomChange with the level', () => {
      // id: szc_dropdown_selection_fires_on_zoom_change
      const onZoomChange = vi.fn();
      const props = {
        zoomLevel: 'Month',
        onZoomChange,
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByText('Month')).toBeInTheDocument();

      const dropdown = screen.getByTestId('zoom-dropdown');
      fireEvent.change(dropdown, { target: { value: 'Week' } });
      expect(onZoomChange).toHaveBeenCalledWith('Week');
    });
  });

  // --- BOUNDARY: EDGE ZOOM LEVELS (2 tests) ---

  describe('boundary: edge zoom levels and custom options', () => {
    describe('edge cases', () => {
      // Decisions: [SFT-08, SFT-83] - Displays 'Year' in trigger at minimum zoom
      it('Displays \'Year\' in trigger when zoomLevel is at minimum', () => {
        // id: szc_displays_year_at_minimum_zoom
        const props = {
          zoomLevel: 'Year',
          onZoomChange: vi.fn(),
        };
        render(<SFTZoomControls {...props} />);

        expect(screen.getByText('Year')).toBeInTheDocument();
      });

      // Decisions: [SFT-08, SFT-83] - Displays 'Day' in trigger at maximum zoom
      it('Displays \'Day\' in trigger when zoomLevel is at maximum', () => {
        // id: szc_displays_day_at_maximum_zoom
        const props = {
          zoomLevel: 'Day',
          onZoomChange: vi.fn(),
        };
        render(<SFTZoomControls {...props} />);

        expect(screen.getByText('Day')).toBeInTheDocument();
      });

    });
  });

  // --- VISUAL: DESIGN TOKEN VERIFICATION (5 tests) ---

  describe('visual: design token verification', () => {
    // Decisions: [SFT-80, SFT-126] - Zoom dropdown trigger uses --bg-row-alt background token
    it('Zoom dropdown trigger uses --bg-row-alt background token', () => {
      // id: szc_visual_trigger_background
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByText('Month')).toBeInTheDocument();

      const trigger = screen.getByTestId('zoom-dropdown');
      expect(trigger).toHaveStyle({ backgroundColor: resolveToken('--bg-row-alt') });
    });

    // Decisions: [SFT-80] - Zoom dropdown trigger uses --border token for border color
    it('Zoom dropdown trigger uses --border token for border color', () => {
      // id: szc_visual_trigger_border
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByText('Month')).toBeInTheDocument();

      const trigger = screen.getByTestId('zoom-dropdown');
      expect(trigger).toHaveStyle({ borderColor: resolveToken('--border') });
    });

    // Decisions: [SFT-80] - Zoom dropdown trigger uses 4px border-radius
    it('Zoom dropdown trigger uses 4px border-radius', () => {
      // id: szc_visual_trigger_border_radius
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByTestId('zoom-dropdown')).toBeInTheDocument();

      const trigger = screen.getByTestId('zoom-dropdown');
      expect(trigger).toHaveStyle({ borderRadius: '4px' });
    });

    // Decisions: [SFT-80, SFT-126] - Zoom dropdown hover uses --in-progress border color
    it('Zoom dropdown hover uses --in-progress border color', async () => {
      // id: szc_visual_trigger_hover_border
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByText('Month')).toBeInTheDocument();

      const dropdown = screen.getByTestId('zoom-dropdown');
      await userEvent.hover(dropdown);
      expect(dropdown).toHaveStyle({ borderColor: resolveToken('--in-progress') });
    });

    // Decisions: [SFT-80, SFT-126] - Zoom dropdown border reverts to --border after mouse leaves
    it('Zoom dropdown border reverts to --border token after mouse leaves', async () => {
      // id: szc_visual_trigger_hover_border_off
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByText('Month')).toBeInTheDocument();

      const dropdown = screen.getByTestId('zoom-dropdown');
      await userEvent.hover(dropdown);
      await userEvent.unhover(dropdown);
      expect(dropdown).toHaveStyle({ borderColor: resolveToken('--border') });
    });

    // Decisions: [SFT-80, SFT-126] - Zoom dropdown text uses --text-primary token
    it('Zoom dropdown text uses --text-primary token', () => {
      // id: szc_visual_dropdown_text_color
      const props = {
        zoomLevel: 'Month',
        onZoomChange: vi.fn(),
      };
      render(<SFTZoomControls {...props} />);

      expect(screen.getByText('Month')).toBeInTheDocument();

      const dropdown = screen.getByTestId('zoom-dropdown');
      expect(dropdown).toHaveStyle({ color: resolveToken('--text-primary') });
    });
  });

});
