// ErrorBoundary.test.tsx
// Generated from errorboundary-test-specs.yaml
// Decision document: decisions-errorboundary.md

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import React from 'react';
import ErrorBoundary from '../../src/components/ErrorBoundary';
import { DashboardProvider } from '../../src/context/DashboardContext';
import { resolveToken } from '../test-utils/tokens';
import { makeDashboardData, makeProject } from '../fixtures/factories';

// --- Throwing helper components ---

function ThrowingComponent({ message }: { message?: string }): never {
  throw new Error(message ?? 'Test error message');
}

function AlwaysThrowingComponent(): never {
  throw new Error('Persistent error');
}

let shouldThrow = true;
function ConditionallyThrowingComponent() {
  if (shouldThrow) {
    throw new Error('Conditional error');
  }
  return <div>Child recovered</div>;
}

// --- Mock data for composition test ---

// A data file as the contract shapes it: one project, no tasks.
const mockData = makeDashboardData({ projects: [makeProject({ id: 'proj-a', name: 'Project Alpha' })] });

describe('ErrorBoundary', () => {

  beforeEach(() => {
    vi.clearAllMocks();
  });

  // --- NORMAL RENDERING (2 tests) ---

  describe('normal rendering', () => {

    // Decisions: [EB-03]
    it('Renders children unmodified when no error has been caught', () => {
      render(
        <ErrorBoundary>
          <div>Child content</div>
        </ErrorBoundary>
      );
      expect(screen.getByText('Child content')).toBeInTheDocument();
      expect(screen.queryByTestId('error-boundary-fallback')).not.toBeInTheDocument();
    });

    // Decisions: [EB-01]
    it('ErrorBoundary is a class component with componentDidCatch', () => {
      render(
        <ErrorBoundary>
          <div>Child content</div>
        </ErrorBoundary>
      );
      expect(screen.getByText('Child content')).toBeInTheDocument();
      expect(ErrorBoundary.prototype).toBeInstanceOf(React.Component);
      expect(ErrorBoundary.getDerivedStateFromError).toBeDefined();
    });
  });

  // --- ERROR CATCHING AND FALLBACK (3 tests) ---

  describe('error catching and fallback', () => {
    let consoleSpy: ReturnType<typeof vi.spyOn>;

    beforeEach(() => {
      consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    });

    afterEach(() => {
      consoleSpy.mockRestore();
    });

    // Decisions: [EB-04, EB-05, EB-10]
    it('Displays fallback UI with error message when child throws during render', () => {
      const { container } = render(
        <ErrorBoundary>
          <ThrowingComponent />
        </ErrorBoundary>
      );
      const fallback = container.querySelector("[data-testid='error-boundary-fallback']");
      expect(fallback).toBeInTheDocument();
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();
      expect(screen.getByText('Test error message')).toBeInTheDocument();
    });

    // Decisions: [EB-05]
    it('Fallback displays the caught error\'s message property', () => {
      render(
        <ErrorBoundary>
          <ThrowingComponent message="Custom error for testing" />
        </ErrorBoundary>
      );
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();
      expect(screen.getByText('Custom error for testing')).toBeInTheDocument();
    });

    // Decisions: [EB-06]
    it('Fallback UI includes a \'Try Again\' button', () => {
      const { container } = render(
        <ErrorBoundary>
          <ThrowingComponent />
        </ErrorBoundary>
      );
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();
      const button = container.querySelector('button');
      expect(button).toBeInTheDocument();
      expect(screen.getByText('Try Again')).toBeInTheDocument();
    });
  });

  // --- RETRY BEHAVIOR (2 tests) ---

  describe('retry behavior', () => {
    let consoleSpy: ReturnType<typeof vi.spyOn>;

    beforeEach(() => {
      shouldThrow = true;
      consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    });

    afterEach(() => {
      consoleSpy.mockRestore();
    });

    // Decisions: [EB-11, EB-03]
    it('Clicking retry button clears error state and re-renders children', () => {
      render(
        <ErrorBoundary>
          <ConditionallyThrowingComponent />
        </ErrorBoundary>
      );
      // Error is caught, fallback shown
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();

      // Set flag so next render succeeds
      shouldThrow = false;

      // Click retry
      fireEvent.click(screen.getByText('Try Again'));

      // Children should now render successfully
      expect(screen.getByText('Child recovered')).toBeInTheDocument();
      expect(screen.queryByTestId('error-boundary-fallback')).not.toBeInTheDocument();
    });

    describe('edge cases', () => {

      // Decisions: [EB-11, EB-04]
      it('Error boundary re-catches error if children throw again after retry', () => {
        render(
          <ErrorBoundary>
            <AlwaysThrowingComponent />
          </ErrorBoundary>
        );
        // First error caught
        expect(screen.getByText('Something went wrong')).toBeInTheDocument();

        // Click retry - children will throw again
        fireEvent.click(screen.getByText('Try Again'));

        // Fallback should re-appear
        expect(screen.getByText('Something went wrong')).toBeInTheDocument();
        expect(screen.queryByTestId('error-boundary-fallback')).toBeInTheDocument();
        expect(screen.getByText('Try Again')).toBeInTheDocument();
      });
    });
  });

  // --- FALLBACK STYLING (3 tests) ---

  describe('fallback styling', () => {
    let consoleSpy: ReturnType<typeof vi.spyOn>;

    beforeEach(() => {
      consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    });

    afterEach(() => {
      consoleSpy.mockRestore();
    });

    // Decisions: [EB-07]
    it('Fallback container uses bgCard background and border token styling', () => {
      const { container } = render(
        <ErrorBoundary>
          <ThrowingComponent />
        </ErrorBoundary>
      );
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();
      const fallback = container.querySelector("[data-testid='error-boundary-fallback']");
      expect(fallback).toHaveStyle({
        backgroundColor: resolveToken('--bg-card'),
        borderColor: resolveToken('--border'),
      });
    });

    // Decisions: [EB-08]
    it('Fallback text uses textPrimary token for color', () => {
      const { container } = render(
        <ErrorBoundary>
          <ThrowingComponent />
        </ErrorBoundary>
      );
      expect(screen.getByText('Something went wrong')).toBeInTheDocument();
      const fallback = container.querySelector("[data-testid='error-boundary-fallback']");
      expect(fallback).toHaveStyle({
        color: resolveToken('--text-primary'),
      });
    });

    // Decisions: [EB-09]
    it('Retry button uses bgCard background, border token, and textPrimary text', () => {
      const { container } = render(
        <ErrorBoundary>
          <ThrowingComponent />
        </ErrorBoundary>
      );
      expect(screen.getByText('Try Again')).toBeInTheDocument();
      const button = container.querySelector('button');
      expect(button).toHaveStyle({
        backgroundColor: resolveToken('--bg-card'),
        borderColor: resolveToken('--border'),
        color: resolveToken('--text-primary'),
      });
    });
  });

  // --- COMPOSITION (1 test) ---

  describe('composition', () => {

    // Decisions: [EB-02]
    it('ErrorBoundary renders within DashboardProvider context', () => {
      render(
        <DashboardProvider data={mockData}>
          <ErrorBoundary>
            <div>Child content</div>
          </ErrorBoundary>
        </DashboardProvider>
      );
      expect(screen.getByText('Child content')).toBeInTheDocument();
      expect(screen.queryByTestId('error-boundary-fallback')).not.toBeInTheDocument();
    });
  });
});
